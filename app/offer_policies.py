"""Revisioned supplier-offer policies, stored in the existing audited ledger."""
from fastapi import Depends
from pydantic import Field
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,guard,lock_org,owned,audit,Schema

class MinimumInput(Schema):
    minimum_order_units:int=Field(ge=1,le=10**7)
    reason:str=Field(min_length=3,max_length=300)

def minimums(s,oid,offer_ids):
    if not offer_ids:return {}
    result={}
    for row in s.scalars(select(Audit).where(Audit.org_id==oid,Audit.action=='offer.minimum_order_updated',Audit.detail['offer_id'].as_string().in_(offer_ids)).order_by(Audit.detail['revision'].as_integer())):
        result[row.detail['offer_id']]=row.detail
    return result

@app.get(P+'/offer-policies')
def list_policies(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id
    offers=s.execute(select(Offer,Supplier,Product).join(Supplier,(Supplier.id==Offer.supplier_id)&(Supplier.org_id==oid)).join(Product,(Product.id==Offer.product_id)&(Product.org_id==oid)).where(Offer.org_id==oid).order_by(Supplier.name,Product.name)).all()
    rules=minimums(s,oid,[x[0].id for x in offers])
    return [{'offer_id':offer.id,'supplier':supplier.name,'product':product.name,'minimum_order_units':rules.get(offer.id,{}).get('minimum_order_units',1),'revision':rules.get(offer.id,{}).get('revision',0),'reason':rules.get(offer.id,{}).get('reason')} for offer,supplier,product in offers]

@app.post(P+'/offers/{offer_id}/minimum-order')
def set_minimum(offer_id:str,data:MinimumInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'});oid=ctx[1].org_id;lock_org(s,oid);owned(s,Offer,offer_id,oid)
    previous=minimums(s,oid,[offer_id]).get(offer_id,{})
    detail={'offer_id':offer_id,'minimum_order_units':data.minimum_order_units,'revision':previous.get('revision',0)+1,'reason':data.reason.strip()}
    audit(s,ctx,'offer.minimum_order_updated',detail);s.flush();return detail
