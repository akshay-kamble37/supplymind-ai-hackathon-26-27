"""Reconcile fictional approved recovery receipts and delivered stock."""
from sqlalchemy import select
from .db import *
from .main import owned,error,output

def receipt_preview(s,oid,a):
    p=owned(s,Purchase,a['purchase_id'],oid)
    plan=owned(s,Plan,p.plan_id,oid)
    if plan.status!='VERIFIED':error(409,'Recovery plan must be executed first')
    shipment=s.scalar(select(Shipment).where(Shipment.org_id==oid,Shipment.plan_id==plan.id))
    if not shipment or shipment.status not in ('PLANNED','DELAYED'):error(409,'Shipment no longer eligible for goods receipt')
    offer=owned(s,Offer,p.offer_id,oid);stock=owned(s,Stock,a['stock_id'],oid)
    if stock.product_id!=offer.product_id:error(409,'Receipt stock must match purchased product')
    received=sum(x.quantity for x in s.scalars(select(PurchaseReceipt).where(PurchaseReceipt.org_id==oid,PurchaseReceipt.purchase_id==p.id)))
    if received+a['quantity']>p.quantity or stock.quantity+a['quantity']>10**7:error(409,'Receipt exceeds purchase or stock limit')
    return {'received':received,'ordered':p.quantity,'quantity':stock.quantity,'reserved':stock.reserved,'shipment_status':shipment.status}

def receive(s,oid,a,operation_id):
    stock=owned(s,Stock,a['stock_id'],oid);q=a['quantity']
    stock.quantity+=q;stock.reserved+=q
    row=PurchaseReceipt(org_id=oid,purchase_id=a['purchase_id'],stock_id=stock.id,operation_id=operation_id,quantity=q)
    s.add(row);s.add(StockMovement(org_id=oid,operation_id=operation_id,stock_id=stock.id,delta=q));s.flush()
    return {'receipt':output(row),'external_commitments':False}

def shipment_preview(s,oid,shipment):
    plan=owned(s,Plan,shipment.plan_id,oid)
    if plan.status!='VERIFIED':error(409,'Verified recovery required')
    purchases=s.scalars(select(Purchase).where(Purchase.org_id==oid,Purchase.plan_id==plan.id)).all()
    reservations=s.scalars(select(Reservation).where(Reservation.org_id==oid,Reservation.plan_id==plan.id)).all()
    required={}
    for row in reservations:required[row.stock_id]=required.get(row.stock_id,0)+row.quantity
    for purchase in purchases:
        receipts=s.scalars(select(PurchaseReceipt).where(PurchaseReceipt.org_id==oid,PurchaseReceipt.purchase_id==purchase.id)).all()
        if sum(r.quantity for r in receipts)!=purchase.quantity:error(409,'All recovery purchases must be received before shipment')
        for row in receipts:required[row.stock_id]=required.get(row.stock_id,0)+row.quantity
    if sum(required.values())!=shipment.quantity:error(409,'Shipment ledger does not reconcile')
    ledger=[]
    for stock_id,q in sorted(required.items()):
        stock=owned(s,Stock,stock_id,oid)
        if stock.quantity<q or stock.reserved<q:error(409,'Reserved stock unavailable')
        ledger.append({'stock_id':stock_id,'required':q,'quantity':stock.quantity,'reserved':stock.reserved})
    return ledger

def consume_delivery(s,oid,shipment,operation_id,ledger):
    for row in ledger:
        stock=owned(s,Stock,row['stock_id'],oid);q=row['required']
        stock.quantity-=q;stock.reserved-=q
        s.add(StockMovement(org_id=oid,operation_id=operation_id,stock_id=stock.id,delta=-q))
    order=owned(s,Order,shipment.order_id,oid);order.status='DELIVERED'
    for d in s.scalars(select(Disruption).where(Disruption.org_id==oid,Disruption.order_id==order.id,Disruption.status.in_(['OPEN','RECOVERY_PLANNED']))):
        d.status='RESOLVED'
    return {'fulfilled_units':sum(r['required'] for r in ledger),'order_id':order.id}
