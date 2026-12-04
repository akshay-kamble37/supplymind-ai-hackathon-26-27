"""Typed, explicitly invoked action gateway. No LLM write permission."""
from typing import Literal
from fastapi import Depends
from pydantic import Field,ValidationError
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,guard,lock_org,owned,output,audit,error,Schema,PLAN,execute,verification
from .intelligence import request_approval,simulation,SimulationInput
from .operations import decide,propose,OperationInput,Procurement,ROLES_BY_KIND
from .notifications import send,NotificationInput
from .lifecycle import reserve,release,quote,cancel,ReserveInput,ReservationRef,QuoteInput,WAREHOUSE_ROLES
from .logistics import create_shipment,request_schedule,decide_schedule,ShipmentPlanRef,ScheduleInput,ScheduleRef,ROLES as LOGISTICS_ROLES

class RunRef(Schema):
    run_id:str=Field(min_length=1,max_length=36)
class PlanRef(Schema):
    plan_id:str=Field(min_length=1,max_length=36)
class OperationRef(Schema):
    operation_id:str=Field(min_length=1,max_length=36)
class PurchaseDraft(Schema):
    request_key:str=Field(min_length=8,max_length=80)
    offer_id:str=Field(min_length=1,max_length=36)
    quantity:int=Field(gt=0,le=10**7)
class Incident(Schema):
    order_id:str=Field(min_length=1,max_length=36)
    kind:Literal['INVENTORY_SHORTAGE','SUPPLIER_DELAY','TRANSPORT_DELAY','DEMAND_SURGE']

def approved_operation(data,ctx,s,kind):
    op=owned(s,BusinessOperation,data.operation_id,ctx[1].org_id)
    if op.kind!=kind: error(422,'Operation kind does not match tool')
    return decide(data.operation_id,'execute',ctx,s)

def receive_any(data,ctx,s):
    op=owned(s,BusinessOperation,data.operation_id,ctx[1].org_id)
    if op.kind not in ('RECEIPT','PURCHASE_RECEIPT','STANDALONE_RECEIPT'):error(422,'Receipt operation required')
    return decide(data.operation_id,'execute',ctx,s)

def draft_purchase(data,ctx,s):
    return propose(OperationInput(request_key=data.request_key,action=Procurement(kind='PROCUREMENT_DRAFT',offer_id=data.offer_id,quantity=data.quantity)),ctx,s)

def incident(data,ctx,s):
    guard(ctx,PLAN);oid=ctx[1].org_id;lock_org(s,oid);owned(s,Order,data.order_id,oid)
    previous=s.scalar(select(Disruption).where(Disruption.org_id==oid,Disruption.order_id==data.order_id,Disruption.kind==data.kind,Disruption.status.in_(['OPEN','RECOVERY_PLANNED'])).limit(1))
    if previous: return output(previous)
    item=Disruption(org_id=oid,order_id=data.order_id,kind=data.kind,status='OPEN')
    s.add(item);s.flush();audit(s,ctx,'disruption.ticket_created',{'id':item.id});return output(item)

# Some tools are deliberately limited to internal demo records, not external suppliers.
ACTIONS={
 'request_human_approval':(RunRef,PLAN,'Create one approval proposal from a current completed recovery run',lambda d,c,s:request_approval(d.run_id,c,s)),
 'execute_recovery_plan':(PlanRef,PLAN,'Execute an approved recovery plan with fresh constraint checks',lambda d,c,s:execute(d.plan_id,c,s)),
 'verify_execution':(PlanRef,None,'Read and compare persisted recovery transaction evidence',lambda d,c,s:verification(d.plan_id,c,s)),
 'transfer_inventory':(OperationRef,ROLES_BY_KIND['TRANSFER'],'Execute an approved transfer operation',lambda d,c,s:approved_operation(d,c,s,'TRANSFER')),
 'receive_inventory':(OperationRef,ROLES_BY_KIND['RECEIPT'],'Execute an approved goods receipt',lambda d,c,s:receive_any(d,c,s)),
 'create_purchase_order':(PurchaseDraft,PLAN,'Persist an internal procurement draft awaiting approval',draft_purchase),
 'submit_purchase_order':(OperationRef,PLAN,'Execute an approved internal procurement commitment; no external order is sent',lambda d,c,s:approved_operation(d,c,s,'PROCUREMENT_DRAFT')),
 'update_shipment_status':(OperationRef,ROLES_BY_KIND['SHIPMENT_STATUS'],'Apply an approved recorded shipment status transition',lambda d,c,s:approved_operation(d,c,s,'SHIPMENT_STATUS')),
 'create_simulation':(SimulationInput,None,'Persist a new isolated scenario simulation',lambda d,c,s:simulation(d,c,s)),
 'create_disruption_ticket':(Incident,PLAN,'Create an internal incident or reuse an existing open incident',incident),
 'reserve_inventory':(ReserveInput,WAREHOUSE_ROLES,'Create an audited internal stock reservation',lambda d,c,s:reserve(d,c,s)),
 'release_inventory':(ReservationRef,WAREHOUSE_ROLES,'Release an active manual reservation',lambda d,c,s:release(d.reservation_id,c,s)),
 'cancel_purchase_order':(OperationRef,PLAN,'Cancel an eligible unexecuted internal procurement draft',lambda d,c,s:cancel(d.operation_id,c,s)),
 'request_supplier_quotation':(QuoteInput,PLAN,'Persist an internal quotation request; no external dispatch',lambda d,c,s:quote(d,c,s)),
 'create_shipment':(ShipmentPlanRef,LOGISTICS_ROLES,'Retrieve shipment created atomically by verified recovery execution',create_shipment),
 'request_shipment_schedule':(ScheduleInput,LOGISTICS_ROLES,'Request approval of an internal shipment schedule',lambda d,c,s:request_schedule(d,c,s)),
 'reschedule_shipment':(ScheduleRef,LOGISTICS_ROLES,'Apply an approved internal shipment schedule',lambda d,c,s:decide_schedule(d.operation_id,'execute',c,s)),
 'send_notification':(NotificationInput,{'admin','manager'},'Deliver an in-app notification to an authorized organization member',lambda d,c,s:send(d,c,s))
}
class Invocation(Schema):
    arguments:dict
class ActionResult(Schema):
    tool:str
    trace_id:str
    result:dict
    external_commitments:Literal[False]=False
@app.get(P+'/action-tools')
def list_actions(ctx=Depends(org_context,scope="function")):
    return [{'name':name,'description':desc,'read_only':name=='verify_execution','roles':sorted(roles) if roles else ['authenticated_member'],'input_schema':schema.model_json_schema(),'output_schema':ActionResult.model_json_schema()} for name,(schema,roles,desc,fn) in ACTIONS.items() if roles is None or ctx[1].role in roles]
@app.post(P+'/action-tools/{name}',response_model=ActionResult)
def invoke(name:str,data:Invocation,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    if name not in ACTIONS: error(404,'Action tool not found')
    schema,roles,desc,fn=ACTIONS[name]
    if roles is not None: guard(ctx,roles)
    if not s.get(Organization,ctx[1].org_id).demo: error(403,'Demonstration organizations only')
    try: parsed=schema.model_validate(data.arguments)
    except ValidationError: error(422,'Invalid action arguments; see the tool input schema')
    result=fn(parsed,ctx,s);trace=uid()
    audit(s,ctx,'action_tool.invoked',{'tool':name,'trace_id':trace})
    return {'tool':name,'trace_id':trace,'result':result,'external_commitments':False}
