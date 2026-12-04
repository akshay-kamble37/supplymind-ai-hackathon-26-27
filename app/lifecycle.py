"""Internal lifecycle tools; all mutations are tenant-scoped and audited."""
from pydantic import Field
from sqlalchemy import select,func
from fastapi import Depends
from .db import *
from .main import app,P,db,org_context,guard,lock_org,owned,output,audit,error,Schema,PLAN,MODELS
WAREHOUSE_ROLES={'admin','manager','warehouse'}
class ReserveInput(Schema):
    stock_id:str
    order_id:str
    quantity:int=Field(gt=0,le=10**7)
    request_key:str=Field(min_length=8,max_length=80)
class ReservationRef(Schema):
    reservation_id:str
class QuoteInput(Schema):
    supplier_id:str
    product_id:str
    quantity:int=Field(gt=0,le=10**7)
    deadline_days:int=Field(gt=0,le=3650)
    request_key:str=Field(min_length=8,max_length=80)
class RuleInput(Schema):
    product_id:str
    daily_demand:int=Field(ge=0,le=10**7)
    replenishment_days:int=Field(ge=0,le=3650)
    safety_stock:int=Field(ge=0,le=10**7)
    penalty_paise_per_unit_day:int=Field(ge=0,le=10**10)
class OperationRef(Schema):
    operation_id:str

def demo(s,oid):
    org=lock_org(s,oid)
    if not org.demo: error(403,'Demonstration organization required')
    return org
@app.post(P+'/manual-reservations',status_code=201)
def reserve(data:ReserveInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,WAREHOUSE_ROLES);oid=ctx[1].org_id;demo(s,oid)
    prior=s.scalar(select(ManualReservation).where(ManualReservation.org_id==oid,ManualReservation.request_key==data.request_key))
    if prior:
        if prior.creator_id!=ctx[0].id or (prior.stock_id,prior.order_id,prior.quantity)!=(data.stock_id,data.order_id,data.quantity): error(409,'Request key reused')
        return output(prior)
    stock=owned(s,Stock,data.stock_id,oid);order=owned(s,Order,data.order_id,oid)
    if order.status!='OPEN' or stock.product_id!=order.product_id: error(409,'Reservation does not match an open order')
    already=s.scalar(select(func.coalesce(func.sum(ManualReservation.quantity),0)).where(ManualReservation.org_id==oid,ManualReservation.order_id==order.id,ManualReservation.status=='ACTIVE'))
    if data.quantity+already>order.quantity or data.quantity>stock.quantity-stock.reserved: error(409,'Reservation exceeds demand or unreserved stock')
    stock.reserved+=data.quantity
    row=ManualReservation(org_id=oid,creator_id=ctx[0].id,status='ACTIVE',**data.model_dump())
    s.add(row);s.flush();audit(s,ctx,'inventory.reserved',{'id':row.id,'quantity':row.quantity});return output(row)
@app.post(P+'/manual-reservations/{reservation_id}/release')
def release(reservation_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,WAREHOUSE_ROLES);oid=ctx[1].org_id;demo(s,oid);row=owned(s,ManualReservation,reservation_id,oid)
    if row.status=='RELEASED': return output(row)
    if row.status!='ACTIVE': error(409,'Reservation not active')
    stock=owned(s,Stock,row.stock_id,oid)
    if stock.reserved<row.quantity: error(409,'Reservation ledger mismatch')
    stock.reserved-=row.quantity;row.status='RELEASED';audit(s,ctx,'inventory.released',{'id':row.id});return output(row)
@app.post(P+'/quote-requests',status_code=201)
def quote(data:QuoteInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;demo(s,oid)
    supplier=owned(s,Supplier,data.supplier_id,oid);owned(s,Product,data.product_id,oid)
    if not supplier.active: error(409,'Supplier inactive')
    old=s.scalar(select(QuoteRequest).where(QuoteRequest.org_id==oid,QuoteRequest.request_key==data.request_key))
    if old:
        if old.creator_id!=ctx[0].id or any(getattr(old,k)!=v for k,v in data.model_dump().items()): error(409,'Request key reused')
        return output(old)
    row=QuoteRequest(org_id=oid,creator_id=ctx[0].id,status='INTERNAL_REQUESTED',**data.model_dump())
    s.add(row);s.flush();audit(s,ctx,'quotation.requested',{'id':row.id,'external_dispatch':False});return output(row)
@app.post(P+'/business-rules')
def rule(data:RuleInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'});oid=ctx[1].org_id;demo(s,oid);owned(s,Product,data.product_id,oid)
    row=s.scalar(select(BusinessRule).where(BusinessRule.org_id==oid,BusinessRule.product_id==data.product_id))
    if not row: row=BusinessRule(org_id=oid,**data.model_dump());s.add(row)
    else:
        for k,v in data.model_dump().items(): setattr(row,k,v)
    s.flush();audit(s,ctx,'business_rule.updated',{'id':row.id});return output(row)
@app.post(P+'/purchase-requests/{operation_id}/cancel')
def cancel(operation_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;demo(s,oid);op=owned(s,BusinessOperation,operation_id,oid)
    if op.kind!='PROCUREMENT_DRAFT': error(422,'Not a procurement draft')
    if op.status=='CANCELLED': return output(op)
    if op.status not in ('AWAITING_APPROVAL','APPROVED','STALE'): error(409,'Only unexecuted purchase requests may be cancelled')
    if op.creator_id!=ctx[0].id and ctx[1].role!='admin': error(403,'Only creator or admin may cancel')
    op.status='CANCELLED';audit(s,ctx,'purchase.cancelled',{'id':op.id});return output(op)
MODELS.update({'manual_reservations':ManualReservation,'quote_requests':QuoteRequest,'business_rules':BusinessRule})
