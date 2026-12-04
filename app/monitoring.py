"""Recorded inventory threshold monitoring and approval expiry.
No automatic purchases, supplier communication, or financial execution.
"""
from fastapi import Depends
from sqlalchemy import select,func
from .db import *
from .main import app,P,db,org_context,lock_org,guard,audit,sync_agent_plan
from .notification_service import deliver,status_changed

def replenishment_rows(s,oid):
    stocks=select(Stock.product_id,func.sum(Stock.quantity-Stock.reserved).label('available')).where(Stock.org_id==oid).group_by(Stock.product_id).subquery()
    rows=[]
    for rule,product,available in s.execute(select(BusinessRule,Product,func.coalesce(stocks.c.available,0)).join(Product,(Product.id==BusinessRule.product_id)&(Product.org_id==oid)).outerjoin(stocks,stocks.c.product_id==Product.id).where(BusinessRule.org_id==oid).order_by(Product.sku)):
        threshold=rule.daily_demand*rule.replenishment_days+rule.safety_stock
        gap=max(0,threshold-available)
        rows.append({'product_id':product.id,'product':product.name,'sku':product.sku,'available_units':available,'reorder_level':threshold,'replenishment_units':gap,'status':'REORDER_REQUIRED' if gap else 'SUFFICIENT'})
    return rows

def refresh(s,ctx):
    oid=ctx[1].org_id;actor=ctx[0].id;org=lock_org(s,oid);stamp=now()
    if not org.demo:return {'expired_plans':0,'expired_operations':0,'reorder_alerts':0}
    plans=s.scalars(select(Plan).where(Plan.org_id==oid,Plan.status.in_(['AWAITING_APPROVAL','APPROVED']),Plan.expires<=stamp)).all()
    operations=s.scalars(select(BusinessOperation).where(BusinessOperation.org_id==oid,BusinessOperation.status.in_(['AWAITING_APPROVAL','APPROVED']),BusinessOperation.created_at<=stamp-86400)).all()
    for p in plans:
        p.status='EXPIRED';sync_agent_plan(s,p);audit(s,ctx,'plan.expired',{'id':p.id})
        deliver(s,oid,p.creator_id,actor,'expiry:plan:'+p.id,'STATUS_CHANGE','Recovery plan expired','Recalculate the recovery proposal before requesting approval.',p.id)
    for op in operations:
        op.status='EXPIRED';audit(s,ctx,'operation.expired',{'id':op.id})
        deliver(s,oid,op.creator_id,actor,'expiry:operation:'+op.id,'STATUS_CHANGE','Operation expired','Review current business records and submit a new request.',op.id)
    alerts=[x for x in replenishment_rows(s,oid) if x['replenishment_units']>0]
    recipients=s.scalars(select(Membership.user_id).where(Membership.org_id==oid,Membership.role.in_(['admin','manager','procurement','warehouse']))).all()
    for row in alerts:
        for recipient in recipients:
            deliver(s,oid,recipient,actor,'reorder:'+row['product_id']+':'+str(stamp//86400),'INVENTORY_ALERT','Replenishment required',row['product']+' is below its configured reorder level. Review current inventory and supplier availability.',row['product_id'])
    return {'expired_plans':len(plans),'expired_operations':len(operations),'reorder_alerts':len(alerts)}

@app.get(P+'/replenishment')
def replenishment(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    return replenishment_rows(s,ctx[1].org_id)

@app.post(P+'/monitoring/refresh')
def monitor(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'});return refresh(s,ctx)
