"""Joint multi-order recovery allocation and atomic approved execution."""
from collections import Counter
from typing import Literal
from fastapi import Depends
from pydantic import Field
from sqlalchemy import select
from ortools.sat.python import cp_model
from .db import *
from .main import app,P,db,org_context,guard,lock_org,owned,output,audit,error,Schema,PLAN,APPROVE,snapshot,fingerprint,approval_current,execute
from .integrated_execution import validate,inputs
from .notification_service import approval_requested,status_changed

class PortfolioInput(Schema):
    order_ids:list[str]=Field(min_length=2,max_length=20)
    objective:Literal['cost','time']='cost'
class ProposalInput(PortfolioInput):
    source_fingerprint:str=Field(min_length=64,max_length=64)
    request_key:str=Field(min_length=8,max_length=80)

def source(s,oid,order_ids):
    if len(set(order_ids))!=len(order_ids):error(422,'Duplicate order')
    orders=[snapshot(s,oid,i) for i in sorted(order_ids)]
    if any(x['order']['status']!='OPEN' for x in orders):error(409,'Portfolio requires open orders')
    if s.scalar(select(ManualReservation.id).where(ManualReservation.org_id==oid,ManualReservation.order_id.in_(order_ids),ManualReservation.status=='ACTIVE').limit(1)):error(409,'Release manual reservations before portfolio planning')
    providers=[output(x) for x in s.scalars(select(TransportProvider).where(TransportProvider.org_id==oid).order_by(TransportProvider.id))]
    if len(providers)>12 or any(len(x['stock'])>40 or len(x['offers'])>40 for x in orders):error(422,'Portfolio scope exceeds supported limits')
    return {'orders':orders,'providers':providers,'budget_paise':orders[0]['budget_paise']-orders[0]['committed_paise']}

def solve(data,objective='cost'):
    model=cp_model.CpModel();budget=data['budget_paise'];providers=data['providers'];stock_caps={};offer_caps={};carrier_caps={};costs=[];arrivals=[];records=[]
    if budget<0 or not providers:return {'status':'CONFIGURATION_REQUIRED','reason':'Available budget and recorded carriers required'}
    if len(data['orders'])>20 or sum(len(s['stock'])+len(s['offers'])+len(providers) for s in data['orders'])>2000:error(422,'Portfolio exceeds supported variable limit')
    for snap in data['orders']:
        order=snap['order'];oid=order['id'];demand=order['quantity'];deadline=order['deadline_days'];stocks=[];offers=[];carriers=[];terms=[];lead_terms=[]
        for x in snap['stock']:
            cap=x['quantity']-x['reserved'];v=model.new_int_var(0,min(demand,cap),'stock_'+oid+'_'+x['id'])
            stock_caps.setdefault(x['id'],(cap,[]))[1].append(v);stocks.append((x,v));terms.append(v)
        for x in snap['offers']:
            if not x['active'] or x['lead_days']>deadline:continue
            cap=min(demand,x['capacity'],budget//x['price_paise'])
            if cap<=0:continue
            v=model.new_int_var(0,cap,'offer_'+oid+'_'+x['id']);use=model.new_bool_var('use_'+oid+'_'+x['id'])
            model.add(v>=x.get('minimum_order_units',1)*use);model.add(v<=cap*use)
            offer_caps.setdefault(x['id'],(x['capacity'],[]))[1].append(v)
            offers.append((x,v));terms.append(v);costs.append(v*x['price_paise']);lead_terms.append(x['lead_days']*use)
        for x in providers:
            if x['capacity']<demand or x['lead_days']>deadline or x['cost_paise']>budget:continue
            v=model.new_bool_var('carrier_'+oid+'_'+x['id']);carriers.append((x,v));costs.append(v*x['cost_paise'])
            carrier_caps.setdefault(x['id'],(x['capacity'],[]))[1].append(demand*v)
        if not carriers:return {'status':'INFEASIBLE','reason':'At least one order lacks a capacity/deadline-qualified carrier'}
        model.add(sum(terms)==demand);model.add(sum(v for x,v in carriers)==1)
        ready=model.new_int_var(0,deadline,'ready_'+oid);model.add_max_equality(ready,lead_terms or [0])
        arrival=model.new_int_var(0,deadline,'arrival_'+oid);model.add(arrival==ready+sum(x['lead_days']*v for x,v in carriers));arrivals.append(arrival)
        records.append((snap,stocks,offers,carriers,ready,arrival))
    for cap,terms in list(stock_caps.values())+list(offer_caps.values())+list(carrier_caps.values()):model.add(sum(terms)<=cap)
    model.add(sum(costs)<=budget)
    model.minimize(sum(costs) if objective=='cost' else sum(arrivals))
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=4;solver.parameters.num_search_workers=1
    status=solver.solve(model)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):return {'status':solver.status_name(status),'reason':'No verified feasible allocation found'}
    plans=[]
    for snap,stocks,offers,carriers,ready,arrival in records:
        carrier=next(x for x,v in carriers if solver.value(v))
        allocations=[{'stock_id':x['id'],'quantity':solver.value(v)} for x,v in stocks if solver.value(v)]
        purchases=[{'offer_id':x['id'],'supplier':x['supplier'],'quantity':solver.value(v),'cost_paise':solver.value(v)*x['price_paise'],'lead_days':x['lead_days']} for x,v in offers if solver.value(v)]
        procurement=sum(x['cost_paise'] for x in purchases)
        candidate={'carrier_id':carrier['id'],'carrier':carrier['name'],'allocations':allocations,'purchases':purchases,'procurement_cost_paise':procurement,'transport_cost_paise':carrier['cost_paise'],'total_cost_paise':procurement+carrier['cost_paise'],'arrival_days':solver.value(arrival),'solver_status':solver.status_name(status),'verified_feasible':True}
        plans.append({'order_id':snap['order']['id'],'customer':snap['order']['customer'],'candidate':candidate})
    result={'status':solver.status_name(status),'plans':plans,'total_cost_paise':sum(x['candidate']['total_cost_paise'] for x in plans),'objective':objective,'source_fingerprint':fingerprint(data),'external_commitments':False,'scope':'Shared capacity within selected orders and common planning window; no fleet calendar or external bookings.'}
    verify(data,result)
    return result

def verify(data,result):
    sources={x['order']['id']:x for x in data['orders']};providers={x['id']:x for x in data['providers']}
    st=Counter();of=Counter();car=Counter();total=0;seen=set()
    for row in result['plans']:
        oid=row['order_id']
        if oid in seen or oid not in sources:error(409,'Invalid portfolio order')
        seen.add(oid);snap=sources[oid];c=row['candidate'];provider=providers.get(c['carrier_id'])
        if not provider:error(409,'Unknown carrier')
        validate(c,{'base':snap,'carrier':provider},{})
        for a in c['allocations']:st[a['stock_id']]+=a['quantity']
        for p in c['purchases']:of[p['offer_id']]+=p['quantity']
        car[provider['id']]+=snap['order']['quantity'];total+=c['total_cost_paise']
    stocks={x['id']:x['quantity']-x['reserved'] for s in sources.values() for x in s['stock']}
    offers={x['id']:x['capacity'] for s in sources.values() for x in s['offers']}
    if seen!=set(sources) or total!=result['total_cost_paise'] or total>data['budget_paise'] or any(q>stocks.get(k,-1) for k,q in st.items()) or any(q>offers.get(k,-1) for k,q in of.items()) or any(q>providers[k]['capacity'] for k,q in car.items()):error(409,'Portfolio shared capacity or budget validation failed')
    return True

@app.post(P+'/portfolio/integrated')
def analyze(data:PortfolioInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id;lock_org(s,oid)
    return solve(source(s,oid,data.order_ids),data.objective)

@app.post(P+'/portfolio/propose',status_code=201)
def propose(data:ProposalInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo:error(403,'Internal execution only')
    action={'kind':'PORTFOLIO_RECOVERY','order_ids':sorted(data.order_ids),'objective':data.objective,'source_fingerprint':data.source_fingerprint}
    old=s.scalar(select(BusinessOperation).where(BusinessOperation.org_id==oid,BusinessOperation.request_key==data.request_key))
    if old:
        if old.creator_id!=ctx[0].id or old.payload['action']!=action:error(409,'Request key reused')
        return output(old)
    current=source(s,oid,data.order_ids)
    if fingerprint(current)!=data.source_fingerprint:error(409,'Planning inputs changed; calculate again')
    result=solve(current,data.objective)
    if not result.get('plans'):error(409,'No feasible portfolio')
    row=BusinessOperation(org_id=oid,kind='PORTFOLIO_RECOVERY',status='AWAITING_APPROVAL',creator_id=ctx[0].id,request_key=data.request_key,payload={'action':action,'preview':result})
    s.add(row);s.flush();approval_requested(s,oid,ctx[0].id,row.id,'portfolio recovery');audit(s,ctx,'portfolio.proposed',{'id':row.id,'total_cost_paise':result['total_cost_paise']})
    return output(row)

def decide(op,decision,ctx,s):
    from fastapi import HTTPException
    oid=ctx[1].org_id;action=op.payload['action'];result=op.payload['preview']
    if decision=='execute':
        guard(ctx,PLAN)
        if op.status=='EXECUTED':return output(op)
        if op.status!='APPROVED':error(409,'Separate approval required')
    else:
        guard(ctx,APPROVE)
        if op.creator_id==ctx[0].id:error(403,'Separate approver required')
        if op.status!='AWAITING_APPROVAL':error(409,'Not awaiting approval')
    if decision=='reject':op.status='REJECTED'
    elif now()>=op.created_at+86400:op.status='EXPIRED'
    elif decision=='execute' and (not approval_current(s,oid,op.approver_id,op.creator_id) or not s.scalar(select(Membership.id).where(Membership.org_id==oid,Membership.user_id==op.creator_id,Membership.role.in_(PLAN)))):op.status='STALE'
    else:
        try:current=source(s,oid,action['order_ids'])
        except HTTPException as exc:
            if exc.status_code not in (404,409,422):raise
            current=None
        if not current or fingerprint(current)!=action['source_fingerprint']:op.status='STALE'
        else:
            verify(current,result)
            if decision=='approve':op.status='APPROVED';op.approver_id=ctx[0].id
            else:
                children=[]
                for item in result['plans']:
                    candidate=item['candidate'];data=inputs(s,oid,item['order_id'],candidate['carrier_id'])
                    proposal=validate(candidate,data,{})
                    p=Plan(org_id=oid,order_id=item['order_id'],creator_id=op.creator_id,approver_id=op.approver_id,status='APPROVED',fingerprint=fingerprint(data),proposal={**proposal,'portfolio_operation_id':op.id},expires=min(now()+3600,op.created_at+86400))
                    s.add(p);s.flush()
                    evidence=execute(p.id,ctx,s)
                    if evidence['plan']['status']!='VERIFIED' or not evidence['verification']['verified']:error(409,'Portfolio execution failed; all changes rolled back')
                    children.append({'plan_id':p.id,'order_id':p.order_id,'shipment_id':evidence['verification']['shipment_id'],'schedule_id':evidence['verification']['schedule_id']})
                op.result={'plans':children,'total_cost_paise':result['total_cost_paise'],'verified':True,'external_commitments':False};op.status='EXECUTED'
    audit(s,ctx,'portfolio.'+decision,{'id':op.id,'status':op.status});status_changed(s,oid,op.creator_id,ctx[0].id,op.id,'portfolio recovery',op.status);s.flush()
    return output(op)

class ScenarioInput(PortfolioInput):
    disabled_warehouse_id:str|None=None
    disabled_supplier_id:str|None=None
    disabled_carrier_id:str|None=None
    supplier_delay_days:int=Field(default=0,ge=0,le=365)
    transport_delay_days:int=Field(default=0,ge=0,le=365)
    demand_percent:int=Field(default=100,ge=100,le=200)

@app.post(P+'/portfolio/simulate')
def simulate(data:ScenarioInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    from copy import deepcopy
    oid=ctx[1].org_id;lock_org(s,oid)
    original=source(s,oid,data.order_ids)
    if data.disabled_warehouse_id:owned(s,Warehouse,data.disabled_warehouse_id,oid)
    if data.disabled_supplier_id:owned(s,Supplier,data.disabled_supplier_id,oid)
    if data.disabled_carrier_id:owned(s,TransportProvider,data.disabled_carrier_id,oid)
    changed=deepcopy(original)
    for snap in changed['orders']:
        order=snap['order'];order['quantity']=(order['quantity']*data.demand_percent+99)//100
        if order['quantity']>10**7:error(422,'Scenario demand exceeds supported limit')
        snap['stock']=[x for x in snap['stock'] if x['warehouse_id']!=data.disabled_warehouse_id]
        for offer in snap['offers']:
            if offer['supplier_id']==data.disabled_supplier_id:offer['active']=False
            offer['lead_days']+=data.supplier_delay_days
    changed['providers']=[x for x in changed['providers'] if x['id']!=data.disabled_carrier_id]
    for provider in changed['providers']:provider['lead_days']+=data.transport_delay_days
    def compare(source_data):
        r=solve(source_data,data.objective)
        r.pop('source_fingerprint',None)
        return {**r,'demand_units':sum(x['order']['quantity'] for x in source_data['orders']),'full_solution_found':bool(r.get('plans')),'max_arrival_days':max((x['candidate']['arrival_days'] for x in r.get('plans',[])),default=None)}
    baseline=compare(original);scenario=compare(changed)
    comparable=baseline['full_solution_found'] and scenario['full_solution_found']
    recommendation=('Review the recorded capacity and deadline constraints; no complete feasible scenario was established.' if not scenario['full_solution_found'] else 'Review the scenario allocation and compare cost and arrival estimates before changing business records.')
    return {'baseline':baseline,'scenario':scenario,'cost_change_paise':scenario['total_cost_paise']-baseline['total_cost_paise'] if comparable else None,'arrival_change_days':scenario['max_arrival_days']-baseline['max_arrival_days'] if comparable else None,'recommendation':recommendation,'isolated':True,'external_commitments':False}
