"""Explicit opt-in PostgreSQL worker; no financial execution or external calls.

Run with python -m app.worker on an authorized host. All work is scoped to
the original requesting member. Each successful step commits its checkpoint.
"""
import os,time,logging
from sqlalchemy import select,delete,func
from .db import *
from .main import PLAN,lock_org,execute,audit
from .workflow_jobs import advance,events
log=logging.getLogger('supplymind.worker')

def resume_approved(s,oid,plan_id):
    """Execute only a creator-opted-in, separately approved internal plan."""
    org=lock_org(s,oid);p=s.get(Plan,plan_id)
    if not p or p.org_id!=oid or p.status!='APPROVED' or p.proposal.get('auto_resume') is not True:return False
    actor=s.get(User,p.creator_id)
    member=s.scalar(select(Membership).where(Membership.org_id==oid,Membership.user_id==p.creator_id))
    if not org.demo or not actor or not member or member.role not in PLAN or (os.getenv('REQUIRE_VERIFIED_EMAIL','false').lower()=='true' and actor.email_verified_at is None):
        p.proposal={**p.proposal,'auto_resume':False}
        return False
    try:
        with s.begin_nested():
            result=execute(p.id,(actor,member),s)
        audit(s,(actor,member),'workflow.approved_plan_resumed',{'id':p.id,'status':result['plan']['status'],'external_commitments':False})
    except Exception as exc:
        # The nested transaction rolls back all partial writes. Disable automatic
        # retry; a human must review and explicitly decide the next action.
        p.proposal={**p.proposal,'auto_resume':False}
        audit(s,(actor,member),'workflow.resume_failed',{'id':p.id,'error_type':type(exc).__name__})
    return True

def tick():
    with Session() as s:
        approved=s.execute(select(Plan.org_id,Plan.id).where(Plan.status=='APPROVED',Plan.proposal['auto_resume'].as_boolean()==True).order_by(Plan.expires,Plan.id).limit(1)).first()
        candidate=s.scalar(select(WorkflowJob.id).outerjoin(AgentRun,(AgentRun.id==WorkflowJob.run_id)&(AgentRun.org_id==WorkflowJob.org_id)).where(WorkflowJob.status=='QUEUED',func.coalesce(AgentRun.result['next_attempt_at'].as_integer(),0)<=now()).order_by(WorkflowJob.created_at,WorkflowJob.id).limit(1))
        event_org=s.scalar(select(DomainEvent.org_id).where(DomainEvent.status=='PENDING').order_by(DomainEvent.created_at,DomainEvent.id).limit(1))
        expiry_org=s.scalar(select(Plan.org_id).where(Plan.status.in_(['AWAITING_APPROVAL','APPROVED']),Plan.expires<=now()).order_by(Plan.expires,Plan.id).limit(1))
        if not expiry_org:expiry_org=s.scalar(select(BusinessOperation.org_id).where(BusinessOperation.status.in_(['AWAITING_APPROVAL','APPROVED']),BusinessOperation.created_at<=now()-86400).order_by(BusinessOperation.created_at,BusinessOperation.id).limit(1))
    if approved:
        with Session.begin() as s:resume_approved(s,approved[0],approved[1])
    if candidate:
        with Session.begin() as s:
            oid=s.scalar(select(WorkflowJob.org_id).where(WorkflowJob.id==candidate))
            if oid:
                org=lock_org(s,oid);job=s.get(WorkflowJob,candidate)
                if job.status=='QUEUED':
                    member=s.scalar(select(Membership).where(Membership.org_id==oid,Membership.user_id==job.requested_by))
                    actor=s.get(User,job.requested_by)
                    if not org.demo or not member or not actor or member.role not in PLAN or (os.getenv('REQUIRE_VERIFIED_EMAIL','false').lower()=='true' and actor.email_verified_at is None):
                        job.status='STALE';job.completed_at=now()
                    else:advance(job,(actor,member),s)
    if event_org:
        with Session.begin() as s:
            org=lock_org(s,event_org)
            pending=s.scalars(select(DomainEvent).where(DomainEvent.org_id==event_org,DomainEvent.status=='PENDING').order_by(DomainEvent.created_at,DomainEvent.id).limit(100)).all()
            member=None
            if org.demo:
                member=s.scalar(select(Membership).where(Membership.org_id==event_org,Membership.role=='admin').order_by(Membership.id).limit(1))
            actor=s.get(User,member.user_id) if member else None
            if actor and pending:events((actor,member),s)
            else:
                for e in pending:e.status='SKIPPED';e.processed_at=now()
    if expiry_org:
        with Session.begin() as s:
            org=lock_org(s,expiry_org)
            member=s.scalar(select(Membership).where(Membership.org_id==expiry_org,Membership.role=='admin').order_by(Membership.id).limit(1))
            actor=s.get(User,member.user_id) if member else None
            if actor and org.demo:
                from .monitoring import refresh
                refresh(s,(actor,member))
    outbox_delivered=0
    with Session.begin() as s:
        from .outbox import dispatch_due
        outbox_delivered=dispatch_due(s,limit=10)
    with Session.begin() as s:
        s.execute(delete(LoginSession).where(LoginSession.expires<=now()))
        s.execute(delete(AccountToken).where(AccountToken.expires<=now()-86400))
        s.execute(delete(AuthRateLimit).where(AuthRateLimit.expires<=now()))
    return bool(approved or candidate or event_org or outbox_delivered)

def main():
    if os.getenv('ENABLE_WORKFLOW_WORKER','false').lower()!='true':raise SystemExit('Worker not enabled')
    if engine.dialect.name!='postgresql':raise SystemExit('Worker requires PostgreSQL')
    logging.basicConfig(level=logging.INFO)
    while True:
        try:tick()
        except Exception as exc:log.warning('Worker tick failed: %s',type(exc).__name__)
        time.sleep(5)

if __name__=='__main__':main()

async def serve(stop,status):
    """Co-located worker; runs only while the web instance is awake."""
    import asyncio
    from starlette.concurrency import run_in_threadpool
    while not stop.is_set():
        try:
            await run_in_threadpool(tick)
            status.update({'state':'RUNNING','last_tick':now(),'last_error_type':None})
        except Exception as exc:
            status.update({'state':'DEGRADED','last_error_type':type(exc).__name__})
            log.warning('Embedded workflow tick failed: %s',type(exc).__name__)
        try:await asyncio.wait_for(stop.wait(),timeout=30)
        except asyncio.TimeoutError:pass
    status['state']='STOPPED'
