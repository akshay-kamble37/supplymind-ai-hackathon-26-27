"""Approved internal shipment schedule; configured lead times, no live carrier dispatch."""
from pydantic import Field
from fastapi import Depends
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,guard,lock_org,owned,output,audit,error,Schema,MODELS,APPROVE
from .notification_service import approval_requested,status_changed
ROLES={'admin','manager','logistics'}
class ScheduleInput(Schema):
    shipment_id:str
    provider_id:str
    ready_days:int=Field(ge=0,le=3650)
    request_key:str=Field(min_length=8,max_length=80)
class ShipmentPlanRef(Schema):
    plan_id:str
class ScheduleRef(Schema):
    operation_id:str
def active_schedule(s,oid,shipment_id):
    pairs=s.execute(select(ShipmentSchedule,BusinessOperation).join(BusinessOperation,(BusinessOperation.id==ShipmentSchedule.operation_id)&(BusinessOperation.org_id==oid)).where(ShipmentSchedule.org_id==oid,ShipmentSchedule.shipment_id==shipment_id,BusinessOperation.status=='EXECUTED')).all()
    if not pairs:return None
    records={row.id:(row,op) for row,op in pairs}
    superseded=set()
    for row,op in pairs:
        previous=op.payload.get('preview',{}).get('previous_schedule_id')
        if previous:
            if previous not in records or previous in superseded or previous==row.id:error(409,'Shipment schedule lineage inconsistent')
            superseded.add(previous)
    heads=[row for row,op in pairs if row.id not in superseded]
    if len(heads)!=1:error(409,'Shipment schedule lineage requires review')
    # A single head must reach every historical row without a cycle.
    seen=set();cursor=heads[0].id
    while cursor:
        if cursor in seen:error(409,'Shipment schedule cycle')
        seen.add(cursor);cursor=records[cursor][1].payload.get('preview',{}).get('previous_schedule_id')
    if seen!=set(records):error(409,'Disconnected shipment schedule history')
    return heads[0]

def schedule_preview(s,oid,action):
    shipment=owned(s,Shipment,action['shipment_id'],oid)
    provider=owned(s,TransportProvider,action['provider_id'],oid)
    order=owned(s,Order,shipment.order_id,oid)
    plan=owned(s,Plan,shipment.plan_id,oid)
    integrated=plan.proposal.get('planning_mode')=='integrated'
    if shipment.status not in ('PLANNED','DELAYED') or plan.status!='VERIFIED': error(409,'Shipment is not eligible for scheduling')
    if provider.capacity<shipment.quantity: error(409,'Carrier capacity insufficient')
    if action['ready_days']<plan.proposal.get('estimated_ready_days',0): error(409,'Stock will not be ready by requested time')
    arrival=action['ready_days']+provider.lead_days
    if arrival>order.deadline_days: error(409,'Configured arrival exceeds order deadline')
    current=active_schedule(s,oid,shipment.id)
    result={'shipment_status':shipment.status,'arrival_days':arrival,'cost_paise':provider.cost_paise,'provider_capacity':provider.capacity,'previous_schedule_id':current.id if current else None}
    if integrated:
        if not current:error(409,'Original internal carrier commitment missing')
        from .integrated_execution import verify_schedule
        if not verify_schedule(s,plan,shipment)[0]:error(409,'Original schedule evidence inconsistent')
        org=s.get(Organization,oid);delta=provider.cost_paise-current.cost_paise
        if not 0<=org.committed_paise+delta<=org.budget_paise:error(409,'Replacement carrier exceeds available budget')
        parent_id=plan.proposal.get('portfolio_operation_id')
        if parent_id:
            siblings=s.scalars(select(Plan).where(Plan.org_id==oid,Plan.id!=plan.id,Plan.proposal['portfolio_operation_id'].as_string()==parent_id,Plan.status=='VERIFIED')).all()
            shared=shipment.quantity
            for sibling in siblings:
                other=s.scalar(select(Shipment).where(Shipment.org_id==oid,Shipment.plan_id==sibling.id))
                if not other:error(409,'Portfolio shipment evidence missing')
                active=active_schedule(s,oid,other.id)
                if not active:error(409,'Portfolio schedule evidence missing')
                if active.provider_id==provider.id:shared+=other.quantity
            if shared>provider.capacity:error(409,'Replacement exceeds shared portfolio carrier capacity')
            result['shared_portfolio_units']=shared
        result.update({'quoted_cost_only':False,'previous_committed_cost_paise':current.cost_paise,'budget_delta_paise':delta,'committed_before_paise':org.committed_paise,'budget_paise':org.budget_paise})
    return result

def preview_current(s,oid,action):
    from fastapi import HTTPException
    try:return schedule_preview(s,oid,action)
    except HTTPException as exc:
        if exc.status_code in (404,409,422):return None
        raise
@app.post(P+'/shipment-schedule-requests',status_code=201)
def request_schedule(data:ScheduleInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,ROLES);oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo: error(403,'Demonstration only')
    action=data.model_dump(exclude={'request_key'})
    old=s.scalar(select(BusinessOperation).where(BusinessOperation.org_id==oid,BusinessOperation.request_key==data.request_key))
    if old:
        if old.kind!='SHIPMENT_SCHEDULE' or old.creator_id!=ctx[0].id or old.payload['action']!=action: error(409,'Request key reused')
        return output(old)
    op=BusinessOperation(org_id=oid,kind='SHIPMENT_SCHEDULE',status='AWAITING_APPROVAL',creator_id=ctx[0].id,request_key=data.request_key,payload={'action':action,'preview':schedule_preview(s,oid,action)})
    s.add(op);s.flush();approval_requested(s,oid,ctx[0].id,op.id,'shipment schedule');audit(s,ctx,'shipment.schedule_requested',{'id':op.id});return output(op)
@app.post(P+'/shipment-schedule-requests/{operation_id}/{decision}')
def decide_schedule(operation_id:str,decision:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo: error(403,'Demonstration only')
    op=owned(s,BusinessOperation,operation_id,oid)
    if op.kind!='SHIPMENT_SCHEDULE': error(422,'Incorrect operation type')
    if decision in ('approve','reject'):
        guard(ctx,APPROVE)
        if op.creator_id==ctx[0].id: error(403,'Separate approver required')
        if op.status!='AWAITING_APPROVAL': error(409,'Not awaiting approval')
        if decision=='reject': op.status='REJECTED'
        elif now()>=op.created_at+86400:op.status='EXPIRED'
        elif preview_current(s,oid,op.payload['action'])!=op.payload['preview']: op.status='STALE'
        else: op.status='APPROVED';op.approver_id=ctx[0].id
    elif decision=='execute':
        guard(ctx,ROLES)
        if op.status=='EXECUTED': return output(op)
        if op.status!='APPROVED' or not op.approver_id: error(409,'Approved schedule required')
        from .main import approval_current
        if now()>=op.created_at+86400 or not approval_current(s,oid,op.approver_id,op.creator_id):
            op.status='EXPIRED' if now()>=op.created_at+86400 else 'STALE'
            audit(s,ctx,'shipment.schedule_invalidated',{'id':op.id,'status':op.status});status_changed(s,oid,op.creator_id,ctx[0].id,op.id,'shipment schedule',op.status);return output(op)
        current=preview_current(s,oid,op.payload['action'])
        if current!=op.payload['preview']: op.status='STALE'
        else:
            a=op.payload['action'];row=ShipmentSchedule(org_id=oid,operation_id=op.id,shipment_id=a['shipment_id'],provider_id=a['provider_id'],ready_days=a['ready_days'],arrival_days=current['arrival_days'],cost_paise=current['cost_paise'])
            delta=current.get('budget_delta_paise',0);org.committed_paise+=delta
            s.add(row);s.flush();op.result={'schedule':output(row),'external_commitments':False,'quoted_cost_only':'budget_delta_paise' not in current,'budget_delta_paise':delta,'previous_schedule_id':current['previous_schedule_id']};op.status='EXECUTED'
    else: error(404,'Unknown decision')
    audit(s,ctx,'shipment.schedule_'+decision,{'id':op.id,'status':op.status})
    status_changed(s,oid,op.creator_id,ctx[0].id,op.id,'shipment schedule',op.status);return output(op)
def create_shipment(data,ctx,s):
    guard(ctx,ROLES);oid=ctx[1].org_id;lock_org(s,oid);plan=owned(s,Plan,data.plan_id,oid)
    # Shipment creation belongs to the atomic recovery execution; never create
    # an independent record that bypasses procurement/reservation verification.
    if plan.status!='VERIFIED': error(409,'Execute the approved recovery plan first')
    shipment=s.scalar(select(Shipment).where(Shipment.org_id==oid,Shipment.plan_id==plan.id))
    if not shipment: error(409,'Recovery transaction missing shipment evidence')
    return {'shipment':output(shipment),'replayed':True,'external_commitments':False}
MODELS.update({'shipment_schedules':ShipmentSchedule})
