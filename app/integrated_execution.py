"""Integrated recovery proposal validation and atomic internal carrier commitment."""
from sqlalchemy import select
from .db import *
from .main import owned,output,snapshot,fingerprint,error

def inputs(s,oid,order_id,carrier_id):
    return {'base':snapshot(s,oid,order_id),'carrier':output(owned(s,TransportProvider,carrier_id,oid))}

def current_hash(s,p):
    if p.proposal.get('planning_mode')=='integrated':
        return fingerprint(inputs(s,p.org_id,p.order_id,p.proposal['carrier_id']))
    return fingerprint(snapshot(s,p.org_id,p.order_id))

def validate(candidate,source,minimums):
    snap=source['base'];carrier=source['carrier'];order=snap['order']
    allocations=candidate['allocations'];purchases=candidate['purchases']
    stocks={x['id']:x for x in snap['stock']};offers={x['id']:x for x in snap['offers']}
    if order['status']!='OPEN' or candidate['carrier_id']!=carrier['id']:error(409,'Plan input no longer eligible')
    if len({x['stock_id'] for x in allocations})!=len(allocations) or len({x['offer_id'] for x in purchases})!=len(purchases):error(409,'Duplicate allocation')
    if not all(x['stock_id'] in stocks and 0<x['quantity']<=stocks[x['stock_id']]['quantity']-stocks[x['stock_id']]['reserved'] for x in allocations):error(409,'Stock allocation invalid')
    for x in purchases:
        o=offers.get(x['offer_id'])
        if not o or not o['active'] or not max(o.get('minimum_order_units',1),minimums.get(o['id'],1))<=x['quantity']<=o['capacity'] or x['cost_paise']!=o['price_paise']*x['quantity'] or x['lead_days']!=o['lead_days']:error(409,'Supplier allocation invalid')
    demand=order['quantity'];ready=max([x['lead_days'] for x in purchases],default=0)
    cost=sum(x['cost_paise'] for x in purchases);total=cost+carrier['cost_paise']
    if sum(x['quantity'] for x in allocations+purchases)!=demand or carrier['capacity']<demand or ready+carrier['lead_days']>order['deadline_days'] or total>snap['budget_paise']-snap['committed_paise']:error(409,'Combined constraints failed')
    if candidate['procurement_cost_paise']!=cost or candidate['transport_cost_paise']!=carrier['cost_paise'] or candidate['total_cost_paise']!=total or candidate['arrival_days']!=ready+carrier['lead_days']:error(409,'Cost or delivery evidence inconsistent')
    return {**candidate,'planning_mode':'integrated','minimum_order_units':minimums,'demand':demand,'available_allocated':sum(x['quantity'] for x in allocations),'shortage':sum(x['quantity'] for x in purchases),'unmet':0,'estimated_ready_days':ready,'reason':None,'assumptions':['Recorded carrier quote; per-shipment capacity; no external booking.']}

def schedule(s,p,shipment):
    proposal=p.proposal
    operation=BusinessOperation(org_id=p.org_id,kind='INTEGRATED_SCHEDULE',status='EXECUTED',creator_id=p.creator_id,approver_id=p.approver_id,request_key='integrated-schedule:'+p.id,payload={'action':{'shipment_id':shipment.id,'provider_id':proposal['carrier_id']},'plan_id':p.id},result={'external_commitments':False,'committed_paise':proposal['transport_cost_paise']})
    s.add(operation);s.flush()
    row=ShipmentSchedule(org_id=p.org_id,operation_id=operation.id,shipment_id=shipment.id,provider_id=proposal['carrier_id'],ready_days=proposal['estimated_ready_days'],arrival_days=proposal['arrival_days'],cost_paise=proposal['transport_cost_paise'])
    s.add(row);s.flush()

def verify_schedule(s,p,shipment):
    if not shipment:return False,None
    row=s.scalar(select(ShipmentSchedule).join(BusinessOperation,BusinessOperation.id==ShipmentSchedule.operation_id).where(ShipmentSchedule.org_id==p.org_id,ShipmentSchedule.shipment_id==shipment.id,BusinessOperation.org_id==p.org_id,BusinessOperation.request_key=='integrated-schedule:'+p.id,BusinessOperation.status=='EXECUTED'))
    q=p.proposal
    valid=bool(row and row.provider_id==q['carrier_id'] and row.cost_paise==q['transport_cost_paise'] and row.arrival_days==q['arrival_days'] and row.ready_days==q['estimated_ready_days'])
    if valid:
        from .logistics import active_schedule
        from fastapi import HTTPException
        try:head=active_schedule(s,p.org_id,shipment.id)
        except HTTPException:return False,row.id
        pairs=s.execute(select(ShipmentSchedule,BusinessOperation).join(BusinessOperation,(BusinessOperation.id==ShipmentSchedule.operation_id)&(BusinessOperation.org_id==p.org_id)).where(ShipmentSchedule.org_id==p.org_id,ShipmentSchedule.shipment_id==shipment.id,BusinessOperation.status=='EXECUTED')).all()
        records={r.id:r for r,op in pairs}
        delta=0
        for replacement,operation in pairs:
            if replacement.id==row.id:continue
            previous=operation.payload.get('preview',{}).get('previous_schedule_id')
            if previous not in records or operation.result.get('quoted_cost_only') is not False or operation.result.get('budget_delta_paise')!=replacement.cost_paise-records[previous].cost_paise:return False,row.id
            delta+=operation.result['budget_delta_paise']
        valid=bool(head and row.cost_paise+delta==head.cost_paise)
    return valid,row.id if row else None
