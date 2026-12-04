"""In-app delivery only; no email, SMS or external dispatch."""
from sqlalchemy import select
from .db import Notification,Membership,now

def deliver(s,oid,recipient,actor,key,kind,title,message,reference=None):
    membership=s.scalar(select(Membership).where(Membership.org_id==oid,Membership.user_id==recipient))
    if not membership: return None
    existing=s.scalar(select(Notification).where(Notification.org_id==oid,Notification.recipient_id==recipient,Notification.request_key==key))
    if existing: return existing
    n=Notification(org_id=oid,recipient_id=recipient,sender_id=actor,request_key=key,kind=kind,title=title,message=message,reference_id=reference)
    s.add(n);s.flush();return n

def approval_requested(s,oid,actor,reference,kind):
    recipients=s.scalars(select(Membership.user_id).where(Membership.org_id==oid,Membership.role.in_(['admin','finance']),Membership.user_id!=actor)).all()
    for recipient in recipients:
        deliver(s,oid,recipient,actor,kind+':'+reference+':request','APPROVAL_REQUEST','Approval required','An internal '+kind+' is awaiting your decision.',reference)

def status_changed(s,oid,creator,actor,reference,kind,status):
    if creator==actor: return
    deliver(s,oid,creator,actor,kind+':'+reference+':'+status,'STATUS_CHANGE','Workflow status updated','Your '+kind+' is now '+status+'.',reference)
