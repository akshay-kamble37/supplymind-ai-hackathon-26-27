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
def schedule_preview(s,oid,action):
    shipment=owned(s,Shipment,action['shipment_id'],oid)
    provider=owned(s,TransportProvider,action['provider_id'],oid)
    order=owned(s,Order,shipment.order_id,oid)
    plan=owned(s,Plan,shipment.plan_id,oid)
    if plan.proposal.get('planning_mode')=='integrated':error(409,'Integrated carrier commitment requires a separately governed compensation before rescheduling')
    if shipment.status not in ('PLANNED','DELAYED') or plan.status!='VERIFIED': error(409,'Shipment is not eligible for scheduling')
    if provider.capacity<shipment.quantity: error(409,'Carrier capacity insufficient')
    if action['ready_days']<plan.proposal.get('estimated_ready_days',0): error(409,'Stock will not be ready by requested time')
    arrival=action['ready_days']+provider.lead_days
    if arrival>order.deadline_days: error(409,'Configured arrival exceeds order deadline')
    current=s.scalars(select(ShipmentSchedule).where(ShipmentSchedule.org_id==oid,ShipmentSchedule.shipment_id==shipment.id).order_by(ShipmentSchedule.created_at.desc(),ShipmentSchedule.id.desc())).first()
    # This is a quote/schedule only. Do not debit a second transport cost or place a real booking.
    return {'shipment_status':shipment.status,'arrival_days':arrival,'cost_paise':provider.cost_paise,'provider_capacity':provider.capacity,'previous_schedule_id':current.id if current else None}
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
        elif schedule_preview(s,oid,op.payload['action'])!=op.payload['preview']: op.status='STALE'
        else: op.status='APPROVED';op.approver_id=ctx[0].id
    elif decision=='execute':
        guard(ctx,ROLES)
        if op.status=='EXECUTED': return output(op)
        if op.status!='APPROVED' or not op.approver_id: error(409,'Approved schedule required')
        from .main import approval_current
        if now()>=op.created_at+86400 or not approval_current(s,oid,op.approver_id,op.creator_id):
            op.status='EXPIRED' if now()>=op.created_at+86400 else 'STALE'
            audit(s,ctx,'shipment.schedule_invalidated',{'id':op.id,'status':op.status});status_changed(s,oid,op.creator_id,ctx[0].id,op.id,'shipment schedule',op.status);return output(op)
        current=schedule_preview(s,oid,op.payload['action'])
        if current!=op.payload['preview']: op.status='STALE'
        else:
            a=op.payload['action'];row=ShipmentSchedule(org_id=oid,operation_id=op.id,shipment_id=a['shipment_id'],provider_id=a['provider_id'],ready_days=a['ready_days'],arrival_days=current['arrival_days'],cost_paise=current['cost_paise'])
            s.add(row);s.flush();op.result={'schedule':output(row),'external_commitments':False,'quoted_cost_only':True};op.status='EXECUTED'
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
