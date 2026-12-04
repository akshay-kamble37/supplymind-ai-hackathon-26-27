"""Tenant-scoped operations with human approval and no external commitments."""
from typing import Literal, Annotated
from pydantic import Field
from sqlalchemy import select
from fastapi import Depends
from .db import *
from .notification_service import approval_requested,status_changed
from .main import app, P, db, org_context, guard, lock_org, owned, audit, output, error, PLAN, APPROVE, Schema, MODELS

class Transfer(Schema):
    kind:Literal['TRANSFER']
    stock_id:str
    destination_warehouse_id:str
    quantity:int=Field(gt=0,le=10**7)
class Receipt(Schema):
    kind:Literal['RECEIPT']
    stock_id:str
    quantity:int=Field(gt=0,le=10**7)
class RecoveryReceipt(Schema):
    kind:Literal['PURCHASE_RECEIPT']
    purchase_id:str
    stock_id:str
    quantity:int=Field(gt=0,le=10**7)
class Procurement(Schema):
    kind:Literal['PROCUREMENT_DRAFT']
    offer_id:str
    quantity:int=Field(gt=0,le=10**7)
class Tracking(Schema):
    kind:Literal['SHIPMENT_STATUS']
    shipment_id:str
    status:Literal['IN_TRANSIT','DELAYED','DELIVERED']
class OperationInput(Schema):
    request_key:str=Field(min_length=8,max_length=80)
    action:Annotated[Transfer|Receipt|RecoveryReceipt|Procurement|Tracking,Field(discriminator='kind')]
class TransportInput(Schema):
    name:str=Field(min_length=1,max_length=120)
    capacity:int=Field(gt=0,le=10**7)
    cost_paise:int=Field(ge=0,le=10**14)
    lead_days:int=Field(ge=0,le=3650)
ROLES_BY_KIND={'TRANSFER':{'admin','manager','warehouse'},'RECEIPT':{'admin','manager','warehouse'},'PURCHASE_RECEIPT':{'admin','manager','warehouse'},'PROCUREMENT_DRAFT':PLAN,'SHIPMENT_STATUS':{'admin','manager','logistics'}}
NEXT={'PLANNED':{'IN_TRANSIT','DELAYED'},'IN_TRANSIT':{'DELAYED','DELIVERED'},'DELAYED':{'IN_TRANSIT','DELIVERED'},'DELIVERED':set()}
def preview(s,oid,action):
    kind=action['kind']
    if kind=='PURCHASE_RECEIPT':
        from .reconciliation import receipt_preview
        return receipt_preview(s,oid,action)
    if kind in ('TRANSFER','RECEIPT'):
        stock=owned(s,Stock,action['stock_id'],oid)
        if kind=='RECEIPT':
            if stock.quantity+action['quantity']>10**7: error(409,'Stock limit exceeded')
            return {'stock_id':stock.id,'quantity_before':stock.quantity,'reserved':stock.reserved,'quantity_after':stock.quantity+action['quantity']}
        w=owned(s,Warehouse,action['destination_warehouse_id'],oid)
        if w.id==stock.warehouse_id: error(422,'Choose a different warehouse')
        if stock.quantity-stock.reserved<action['quantity']: error(409,'Insufficient unreserved stock')
        dest=s.scalar(select(Stock).where(Stock.org_id==oid,Stock.product_id==stock.product_id,Stock.warehouse_id==w.id))
        if dest and dest.quantity+action['quantity']>10**7: error(409,'Destination stock limit exceeded')
        return {'source_quantity':stock.quantity,'source_reserved':stock.reserved,'destination_quantity':dest.quantity if dest else 0,'destination_stock_id':dest.id if dest else None}
    if kind=='PROCUREMENT_DRAFT':
        offer=owned(s,Offer,action['offer_id'],oid); supplier=owned(s,Supplier,offer.supplier_id,oid)
        if not supplier.active or offer.capacity<action['quantity']: error(409,'Supplier capacity unavailable')
        org=s.get(Organization,oid); cost=offer.price_paise*action['quantity']
        if cost>org.budget_paise-org.committed_paise: error(409,'Insufficient budget')
        return {'cost_paise':cost,'capacity':offer.capacity,'price_paise':offer.price_paise,'committed_paise':org.committed_paise,'budget_paise':org.budget_paise}
    shipment=owned(s,Shipment,action['shipment_id'],oid)
    if action['status'] not in NEXT.get(shipment.status,set()): error(409,'Invalid shipment transition')
    result={'previous_status':shipment.status,'next_status':action['status']}
    if action['status'] in ('IN_TRANSIT','DELIVERED'):
        from .reconciliation import shipment_preview
        result['stock_ledger']=shipment_preview(s,oid,shipment)
    return result
@app.post(P+'/transport-providers',status_code=201)
def provider(data:TransportInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','logistics'}); oid=ctx[1].org_id; lock_org(s,oid)
    p=TransportProvider(org_id=oid,**data.model_dump()); s.add(p); s.flush(); audit(s,ctx,'transport.created',{'id':p.id}); return output(p)
@app.post(P+'/operations',status_code=201)
def propose(data:OperationInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id; action=data.action.model_dump(); guard(ctx,ROLES_BY_KIND[action['kind']]); org=lock_org(s,oid)
    if not org.demo: error(403,'Demonstration organizations only')
    old=s.scalar(select(BusinessOperation).where(BusinessOperation.org_id==oid,BusinessOperation.request_key==data.request_key))
    if old:
        if old.creator_id!=ctx[0].id or old.payload['action']!=action: error(409,'Request key already used')
        return output(old)
    op=BusinessOperation(org_id=oid,kind=action['kind'],status='AWAITING_APPROVAL',payload={'action':action,'preview':preview(s,oid,action)},creator_id=ctx[0].id,request_key=data.request_key)
    s.add(op); s.flush(); audit(s,ctx,'operation.proposed',{'id':op.id,'kind':op.kind}); approval_requested(s,oid,ctx[0].id,op.id,'operation'); return output(op)
@app.post(P+'/operations/{operation_id}/{decision}')
def decide(operation_id:str,decision:Literal['approve','reject','execute'],ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id; org=lock_org(s,oid); op=owned(s,BusinessOperation,operation_id,oid)
    if not org.demo: error(403,'Demonstration organizations only')
    action=op.payload['action']; kind=op.kind
    if kind not in ROLES_BY_KIND:error(422,'Use the correct operation workflow')
    if decision!='execute':
        guard(ctx,APPROVE)
        if op.creator_id==ctx[0].id: error(403,'Separate approver required')
        if op.status!='AWAITING_APPROVAL': error(409,'Not awaiting approval')
        if decision=='reject': op.status='REJECTED'
        else:
            if preview(s,oid,action)!=op.payload['preview']: op.status='STALE'
            else: op.status='APPROVED'; op.approver_id=ctx[0].id
    else:
        guard(ctx,ROLES_BY_KIND[kind])
        if op.status=='EXECUTED': return output(op)
        if op.status!='APPROVED' or not op.approver_id: error(409,'Approved operation required')
        current=preview(s,oid,action)
        if current!=op.payload['preview']: op.status='STALE'
        else:
            q=action.get('quantity',0); result={'external_commitments':False}
            if kind in ('RECEIPT','TRANSFER'):
                stock=owned(s,Stock,action['stock_id'],oid); delta=q if kind=='RECEIPT' else -q; stock.quantity+=delta
                s.add(StockMovement(org_id=oid,operation_id=op.id,stock_id=stock.id,delta=delta))
                if kind=='TRANSFER':
                    dest=s.scalar(select(Stock).where(Stock.org_id==oid,Stock.product_id==stock.product_id,Stock.warehouse_id==action['destination_warehouse_id']))
                    if not dest:
                        dest=Stock(org_id=oid,product_id=stock.product_id,warehouse_id=action['destination_warehouse_id'],quantity=0,reserved=0); s.add(dest); s.flush()
                    dest.quantity+=q; s.add(StockMovement(org_id=oid,operation_id=op.id,stock_id=dest.id,delta=q)); result['destination_stock_id']=dest.id
                result['stock_id']=stock.id; result['quantity_after']=stock.quantity
            elif kind=='PURCHASE_RECEIPT':
                from .reconciliation import receive
                result.update(receive(s,oid,action,op.id))
            elif kind=='PROCUREMENT_DRAFT':
                offer=owned(s,Offer,action['offer_id'],oid); offer.capacity-=q; org.committed_paise+=current['cost_paise']
                result.update({'internal_purchase_reference':op.id,'cost_paise':current['cost_paise'],'quantity':q,'supplier_offer_id':offer.id})
            else:
                shipment=owned(s,Shipment,action['shipment_id'],oid)
                if action['status']=='DELIVERED':
                    from .reconciliation import consume_delivery
                    result.update(consume_delivery(s,oid,shipment,op.id,current['stock_ledger']))
                shipment.status=action['status']
                s.add(ShipmentEvent(org_id=oid,shipment_id=shipment.id,operation_id=op.id,status=shipment.status)); result.update({'shipment_id':shipment.id,'status':shipment.status})
            op.result=result; op.status='EXECUTED'; s.flush()
    audit(s,ctx,'operation.'+decision,{'id':op.id,'status':op.status}); status_changed(s,oid,op.creator_id,ctx[0].id,op.id,'operation',op.status); return output(op)
@app.post(P+'/disruptions/detect')
def detect(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN); oid=ctx[1].org_id; lock_org(s,oid); created=[]
    for order in s.scalars(select(Order).where(Order.org_id==oid,Order.status=='OPEN')):
        stocks=s.scalars(select(Stock).where(Stock.org_id==oid,Stock.product_id==order.product_id)).all()
        if sum(x.quantity-x.reserved for x in stocks)>=order.quantity: continue
        old=s.scalar(select(Disruption).where(Disruption.org_id==oid,Disruption.order_id==order.id,Disruption.kind=='INVENTORY_SHORTAGE',Disruption.status=='OPEN').limit(1))
        if not old:
            d=Disruption(org_id=oid,order_id=order.id,kind='INVENTORY_SHORTAGE');s.add(d);s.flush();created.append(d.id)
    audit(s,ctx,'disruption.detected',{'ids':created});return {'created':created}
MODELS.update({'operations':BusinessOperation,'stock_movements':StockMovement,'transport-providers':TransportProvider,'shipment_events':ShipmentEvent,'simulation_records':SimulationRecord,'purchase_receipts':PurchaseReceipt})
