"""Read-only optimization on explicitly recorded fictional data."""
from pydantic import Field,model_validator
from typing import Literal
from fastapi import Depends
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,guard,lock_org,owned,output,audit,error,Schema,MODELS,snapshot,fingerprint,PLAN
from .intelligence import twin
from .routing import solve_route

class MatrixInput(Schema):
    name:str=Field(min_length=1,max_length=120)
    stops:list[str]=Field(min_length=2,max_length=12)
    minutes:list[list[int]]
    demands:list[int]
    vehicle_capacity:int=Field(gt=0,le=10**7)
    deadline_minutes:int=Field(gt=0,le=10**7)
    @model_validator(mode='after')
    def validate_matrix(self):
        n=len(self.stops)
        if len(set(self.stops))!=n or any(not v.strip() or len(v)>120 for v in self.stops):raise ValueError('Distinct bounded stop names required')
        if len(self.minutes)!=n or any(len(r)!=n for r in self.minutes):raise ValueError('Square matrix required')
        if any(v<0 or v>10**6 or (i==j and v!=0) or (i!=j and v==0) for i,row in enumerate(self.minutes) for j,v in enumerate(row)):raise ValueError('Invalid travel times')
        if len(self.demands)!=n or self.demands[0]!=0 or any(v<0 or v>10**7 for v in self.demands):raise ValueError('Demand required at every stop, zero at depot')
        return self
class PerformanceInput(Schema):
    supplier_id:str
    promised_day:int=Field(ge=0,le=36500)
    received_day:int=Field(ge=0,le=36500)
    ordered_units:int=Field(gt=0,le=10**7)
    accepted_units:int=Field(ge=0,le=10**7)
    reference:str=Field(min_length=1,max_length=100)
class PortfolioInput(Schema):
    order_ids:list[str]=Field(min_length=1,max_length=20)

@app.post(P+'/route-matrices',status_code=201)
def matrix(data:MatrixInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','logistics'});oid=ctx[1].org_id;lock_org(s,oid)
    row=RouteMatrix(org_id=oid,name=data.name,matrix=data.model_dump(exclude={'name'}),creator_id=ctx[0].id)
    s.add(row);s.flush();audit(s,ctx,'route.matrix_created',{'id':row.id});return output(row)
@app.get(P+'/route-matrices/{record_id}/optimize')
def route(record_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    row=owned(s,RouteMatrix,record_id,ctx[1].org_id)
    return solve_route(row.matrix)
@app.post(P+'/supplier-performance',status_code=201)
def performance(data:PerformanceInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;lock_org(s,oid);owned(s,Supplier,data.supplier_id,oid)
    if data.accepted_units>data.ordered_units:error(422,'Accepted quantity exceeds ordered')
    row=SupplierPerformance(org_id=oid,**data.model_dump());s.add(row);s.flush();audit(s,ctx,'supplier.performance_recorded',{'id':row.id});return output(row)
@app.post(P+'/twin-snapshots/{order_id}',status_code=201)
def save_twin(order_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id;lock_org(s,oid);source=snapshot(s,oid,order_id);graph=twin(order_id,ctx,s);digest=fingerprint({'source':source,'graph':graph})
    row=s.scalar(select(TwinSnapshot).where(TwinSnapshot.org_id==oid,TwinSnapshot.order_id==order_id,TwinSnapshot.snapshot_hash==digest))
    if row:return output(row)
    row=TwinSnapshot(org_id=oid,order_id=order_id,snapshot_hash=digest,source=source,graph=graph);s.add(row);s.flush();audit(s,ctx,'twin.snapshot_created',{'id':row.id});return output(row)

@app.get(P+'/twin-snapshots/{snapshot_id}')
def load_twin(snapshot_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    return output(owned(s,TwinSnapshot,snapshot_id,ctx[1].org_id))

@app.post(P+'/portfolio/optimize')
def portfolio(data:PortfolioInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    from ortools.sat.python import cp_model
    oid=ctx[1].org_id;org=lock_org(s,oid)
    if len(set(data.order_ids))!=len(data.order_ids):error(422,'Duplicate orders')
    snapshots=[snapshot(s,oid,i) for i in data.order_ids]
    if any(x['order']['status']!='OPEN' for x in snapshots):error(409,'Only open orders supported')
    model=cp_model.CpModel();stock_vars={};offer_vars={};costs=[];variables=[]
    for snap in snapshots:
        o=snap['order'];demand=o['quantity'];terms=[]
        for st in snap['stock']:
            available=st['quantity']-st['reserved']
            v=model.new_int_var(0,min(demand,available),'s_'+o['id']+'_'+st['id']);terms.append(v)
            stock_vars.setdefault(st['id'],(available,[]))[1].append(v);variables.append((o['id'],'stock',st['id'],v,0))
        for offer in snap['offers']:
            if not offer['active'] or offer['lead_days']>o['deadline_days']:continue
            v=model.new_int_var(0,min(demand,offer['capacity'],(org.budget_paise-org.committed_paise)//offer['price_paise']),'p_'+o['id']+'_'+offer['id']);terms.append(v)
            used=model.new_bool_var('used_'+o['id']+'_'+offer['id']);model.add(v>=offer.get('minimum_order_units',1)*used);model.add(v<=min(demand,offer['capacity'])*used)
            offer_vars.setdefault(offer['id'],(offer['capacity'],[]))[1].append(v);costs.append(v*offer['price_paise']);variables.append((o['id'],'offer',offer['id'],v,offer['price_paise']))
        model.add(sum(terms)==demand)
    if len(variables)>3000:error(422,'Portfolio exceeds supported problem size')
    for cap,vs in list(stock_vars.values())+list(offer_vars.values()):model.add(sum(vs)<=cap)
    budget=org.budget_paise-org.committed_paise
    model.add(sum(costs)<=budget);model.minimize(sum(costs))
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=4;solver.parameters.num_search_workers=1
    status=solver.solve(model)
    feasible=status in (cp_model.OPTIMAL,cp_model.FEASIBLE)
    allocations=[{'order_id':o,'kind':kind,'record_id':id,'quantity':solver.value(v),'cost_paise':solver.value(v)*price} for o,kind,id,v,price in variables if feasible and solver.value(v)]
    total=sum(x['cost_paise'] for x in allocations)
    verified=feasible and total<=budget and all(sum(x['quantity'] for x in allocations if x['order_id']==snap['order']['id'])==snap['order']['quantity'] for snap in snapshots) and all(sum(x['quantity'] for x in allocations if x['kind']==kind and x['record_id']==id)<=cap for kind,items in [('stock',stock_vars),('offer',offer_vars)] for id,(cap,vs) in items.items())
    if feasible and not verified:error(500,'Independent allocation validation failed')
    return {'solver_status':solver.status_name(status),'verified_feasible':verified,'allocations':allocations,'procurement_cost_paise':total if feasible else None,'budget_paise':budget,'scope':'multi-order shared inventory and supplier capacity; transport not committed','external_commitments':False}
MODELS.update({'route_matrices':RouteMatrix,'supplier_performance':SupplierPerformance,'twin_snapshots':TwinSnapshot})

class IntegratedInput(Schema):
    order_id:str
    objective:Literal['cost','time','risk']='cost'
    minimum_order_units:dict[str,int]=Field(default_factory=dict,max_length=40)
    @model_validator(mode='after')
    def check_minimums(self):
        if any(not 1<=v<=10**7 for v in self.minimum_order_units.values()):raise ValueError('Minimum quantity out of range')
        return self
@app.post(P+'/integrated-planning')
def integrated_planning(data:IntegratedInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    from .main import tool_snapshot
    from .integrated_solver import candidates
    oid=ctx[1].org_id;lock_org(s,oid);snap=tool_snapshot(s,oid,data.order_id)
    if not set(data.minimum_order_units).issubset({x['id'] for x in snap['offers']}):error(422,'Minimum quantity refers to an offer outside the selected order')
    result=candidates(snap,data.minimum_order_units,data.objective)
    audit(s,ctx,'integrated_planning.calculated',{'order_id':data.order_id,'objective':data.objective,'status':result['status'],'candidate_count':len(result['candidates'])})
    return result

class IntegratedProposalInput(IntegratedInput):
    carrier_id:str
    expected_candidate:dict

@app.post(P+'/integrated-plans')
def integrated_proposal(data:IntegratedProposalInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    from .main import tool_snapshot
    from .integrated_solver import candidates
    from .integrated_execution import inputs,validate
    from .notification_service import approval_requested
    guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo:error(403,'Internal planning only')
    snap=tool_snapshot(s,oid,data.order_id)
    if snap['order']['status']!='OPEN':error(409,'Order already planned')
    if s.scalar(select(ManualReservation.id).where(ManualReservation.org_id==oid,ManualReservation.order_id==data.order_id,ManualReservation.status=='ACTIVE').limit(1)):error(409,'Release manual reservations before integrated planning')
    if not set(data.minimum_order_units).issubset({x['id'] for x in snap['offers']}):error(422,'Minimum quantity outside selected order')
    candidate=next((x for x in candidates(snap,data.minimum_order_units,data.objective)['candidates'] if x['carrier_id']==data.carrier_id),None)
    if not candidate or candidate!=data.expected_candidate:error(409,'Candidate changed; compare current alternatives again')
    source=inputs(s,oid,data.order_id,data.carrier_id);proposal=validate(candidate,source,data.minimum_order_units)
    p=Plan(org_id=oid,order_id=data.order_id,creator_id=ctx[0].id,status='AWAITING_APPROVAL',fingerprint=fingerprint(source),proposal=proposal,expires=now()+3600)
    s.add(p);s.flush();audit(s,ctx,'plan.integrated_generated',{'id':p.id,'total_cost_paise':proposal['total_cost_paise']});approval_requested(s,oid,ctx[0].id,p.id,'integrated recovery plan')
    return output(p)
