"""Authenticated recipient-specific notification routes."""
from fastapi import Depends
from pydantic import Field
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,guard,lock_org,error,audit,output,Schema
from .notification_service import deliver

class NotificationInput(Schema):
    recipient_id:str=Field(min_length=1,max_length=36)
    title:str=Field(min_length=1,max_length=160)
    message:str=Field(min_length=1,max_length=1000)
    request_key:str=Field(min_length=8,max_length=80)
@app.get(P+'/notifications')
def notifications(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id
    records=s.scalars(select(Notification).where(Notification.org_id==oid,Notification.recipient_id==ctx[0].id).order_by(Notification.created_at.desc(),Notification.id).limit(200)).all()
    return [output(n) for n in records]
@app.get(P+'/team-members')
def members(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'})
    records=s.execute(select(Membership,User.name).join(User,User.id==Membership.user_id).where(Membership.org_id==ctx[1].org_id)).all()
    return [{'user_id':m.user_id,'name':name,'role':m.role} for m,name in records]
@app.post(P+'/notifications',status_code=201)
def send(data:NotificationInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'});oid=ctx[1].org_id;lock_org(s,oid)
    n=deliver(s,oid,data.recipient_id,ctx[0].id,'manual:'+data.request_key,'MESSAGE',data.title,data.message)
    if not n: error(404,'Recipient not found')
    if n.sender_id!=ctx[0].id or n.title!=data.title or n.message!=data.message: error(409,'Request key already used')
    audit(s,ctx,'notification.delivered',{'id':n.id,'channel':'in_app'})
    return {'notification':output(n),'channel':'in_app','external_delivery':False}
@app.post(P+'/notifications/{notification_id}/read')
def mark_read(notification_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    n=s.scalar(select(Notification).where(Notification.id==notification_id,Notification.org_id==ctx[1].org_id,Notification.recipient_id==ctx[0].id).with_for_update())
    if not n: error(404,'Notification not found')
    if n.read_at is None: n.read_at=now()
    return output(n)
