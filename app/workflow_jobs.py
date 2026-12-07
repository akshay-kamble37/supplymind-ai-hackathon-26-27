"""Durable job queue for deterministic, read-only analysis.

No automatic financial actions. Explicit authenticated processing is supported
on free hosting; a separately operated worker may be added later.
"""
from fastapi import Depends, Query
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,guard,lock_org,owned,output,audit,error,PLAN,MODELS,snapshot,fingerprint
from .intelligence import copilot,CopilotInput,TEMPLATES,resume_graph
from .main import tool_snapshot
from .summaries import summary
from .intelligence import LOCALES
import time

@app.post(P+'/workflow-jobs/enqueue')
def enqueue(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function"),locale:str="en"):
    if locale not in LOCALES:error(422,"Unsupported locale")
    guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo: error(403,'Demo organizations only')
    items=[]
    from sqlalchemy import func,or_
    available=select(Stock.product_id,func.sum(Stock.quantity-Stock.reserved).label('units')).where(Stock.org_id==oid).group_by(Stock.product_id).subquery()
    reported=select(Disruption.order_id).where(Disruption.org_id==oid,Disruption.status=='OPEN')
    # Keyset-free scan of every eligible order, not the first 100 open orders.
    # Bound the batch transparently; pending events remain pending if it fails.
    orders=s.scalars(select(Order).outerjoin(available,available.c.product_id==Order.product_id).where(Order.org_id==oid,Order.status=='OPEN',or_(func.coalesce(available.c.units,0)<Order.quantity,Order.id.in_(reported))).order_by(Order.id).limit(501)).all()
    if len(orders)>500:error(422,'More than 500 affected orders; split the operational scope before processing')
    for order in orders:
        digest=fingerprint(tool_snapshot(s,oid,order.id))
        prior=s.scalar(select(WorkflowJob).where(WorkflowJob.org_id==oid,WorkflowJob.order_id==order.id,WorkflowJob.workflow=='recovery',WorkflowJob.snapshot_hash==digest))
        if prior: continue
        row=WorkflowJob(org_id=oid,order_id=order.id,requested_by=ctx[0].id,workflow='recovery',status='QUEUED',snapshot_hash=digest)
        s.add(row);s.flush()
        # Persist locale in the existing AgentRun schema at enqueue time.
        run=AgentRun(org_id=oid,order_id=order.id,user_id=ctx[0].id,request='Disruption event: analyze recovery options',locale=locale,status='RUNNING',result={'events':[],'next_index':0,'attempts':0,'manual_retries':0,'workflow':'recovery','selected_tools':TEMPLATES['recovery'],'snapshot_fingerprint':fingerprint(snapshot(s,oid,order.id)),'analysis_fingerprint':digest,'mode':'checkpointed_deterministic_langgraph','external_commitments':False,'locale_requested':locale})
        s.add(run);s.flush();row.run_id=run.id;items.append(row.id)
    audit(s,ctx,'workflow.enqueued',{'ids':items});return {'queued':items,'external_commitments':False}
def job_context(job,ctx,s):
    oid=ctx[1].org_id
    if job.requested_by!=ctx[0].id and ctx[1].role!='admin':error(404,'Workflow not found')
    actor=s.get(User,job.requested_by)
    member=s.scalar(select(Membership).where(Membership.org_id==oid,Membership.user_id==job.requested_by))
    if not actor or not member or member.role not in PLAN:return None
    import os
    if os.getenv('REQUIRE_VERIFIED_EMAIL','false').lower()=='true' and actor.email_verified_at is None:return None
    return actor,member

def job_progress(job,s):
    run=s.get(AgentRun,job.run_id) if job.run_id else None
    checkpoint=run.result if run and run.org_id==job.org_id else {}
    total=len(TEMPLATES[job.workflow])
    return {**output(job),'locale':run.locale if run and run.org_id==job.org_id else 'en','localized_summary':checkpoint.get('localized_summary'),'steps_completed':checkpoint.get('next_index',0),'steps_total':total,'attempts':checkpoint.get('attempts',0),'manual_retries':checkpoint.get('manual_retries',0),'next_attempt_at':checkpoint.get('next_attempt_at'),'last_error_type':checkpoint.get('last_error'),'failed_tool':checkpoint.get('failed_tool'),'last_failure_at':checkpoint.get('last_failure_at'),'events':[{'tool':e['tool'],'agent':e['agent'],'duration_ms':e['duration_ms'],'trace_id':e['trace_id']} for e in checkpoint.get('events',[])],'external_commitments':False}

def stale(job,run):
    job.status='STALE';job.completed_at=now()
    if run:run.status='STALE'

def advance(job,ctx,s):
    oid=ctx[1].org_id
    if job.status in ('COMPLETED','STALE','FAILED'): return job_progress(job,s)
    if job.status!='QUEUED': error(409,'Job not queued')
    selected=TEMPLATES[job.workflow]
    run=owned(s,AgentRun,job.run_id,oid) if job.run_id else None
    snap=tool_snapshot(s,oid,job.order_id)
    basic=fingerprint(snapshot(s,oid,job.order_id));full=fingerprint(snap)
    # Legacy jobs retain their original base hash. New jobs bind all tool inputs.
    if job.snapshot_hash not in (basic,full) or (run and run.result.get('analysis_fingerprint',full)!=full):
        stale(job,run);return job_progress(job,s)
    if run and not run.result.get('analysis_fingerprint') and run.result.get('next_index',0)>0:
        # Do not mix evidence collected before a complete input fingerprint existed.
        stale(job,run);return job_progress(job,s)
    if not run:
        run=AgentRun(org_id=oid,order_id=job.order_id,user_id=ctx[0].id,request='Disruption event: analyze recovery options',locale='en',status='RUNNING',result={'events':[],'next_index':0,'attempts':0,'manual_retries':0,'workflow':job.workflow,'selected_tools':selected,'snapshot_fingerprint':basic,'analysis_fingerprint':full,'mode':'checkpointed_deterministic_langgraph','external_commitments':False})
        s.add(run);s.flush();job.run_id=run.id
    checkpoint=dict(run.result);index=checkpoint['next_index'];events=list(checkpoint['events'])
    previous=dict(checkpoint);previous_index=index
    if checkpoint.get('next_attempt_at',0)>now():return job_progress(job,s)
    if index>=len(selected):error(409,'Invalid checkpoint')
    try:
        events,native=resume_graph(selected,snap,job.id,checkpoint.get('native_checkpoint'),events)
        index=len(events)
        if not previous_index<index<=len(selected) or [e['tool'] for e in events]!=selected[:index]:raise RuntimeError('Checkpoint tool sequence mismatch')
        checkpoint.update({'events':events,'next_index':index,'attempts':0,'analysis_fingerprint':full,'native_checkpoint':native,'mode':'native_checkpointed_langgraph'})
        checkpoint.pop('last_error',None);checkpoint.pop('failed_tool',None);checkpoint.pop('last_failure_at',None);checkpoint.pop('next_attempt_at',None)
        if index==len(selected):
            localized=summary(run.locale,events,[])
            checkpoint.update({'locale_requested':run.locale,'localized_summary':localized,'localized_summary_available':not localized['fallback']})
            run.status='COMPLETED';job.status='COMPLETED';job.completed_at=now()
        audit(s,ctx,'workflow.step_completed',{'job_id':job.id,'index':index,'tool':selected[index-1]})
    except Exception as exc:
        # Keep the last committed checkpoint when a graph step fails.
        checkpoint=previous
        attempts=checkpoint.get('attempts',0)+1
        checkpoint.update({'attempts':attempts,'last_error':type(exc).__name__,'failed_tool':selected[previous_index],'last_failure_at':now()})
        if attempts>=3:
            run.status='FAILED';job.status='FAILED';job.completed_at=now();checkpoint.pop('next_attempt_at',None)
        else:checkpoint['next_attempt_at']=now()+min(120,15*2**(attempts-1))
        audit(s,ctx,'workflow.step_failed',{'job_id':job.id,'attempts':attempts,'error_type':type(exc).__name__})
    run.result=checkpoint;s.flush()
    return job_progress(job,s)

@app.get(P+'/workflow-jobs/{job_id}/progress')
def progress(job_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);job=owned(s,WorkflowJob,job_id,ctx[1].org_id)
    if job.requested_by!=ctx[0].id and ctx[1].role!='admin':error(404,'Workflow not found')
    return job_progress(job,s)

@app.post(P+'/workflow-jobs/{job_id}/retry')
def retry(job_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid);job=owned(s,WorkflowJob,job_id,oid)
    if not org.demo:error(403,'Internal execution only')
    original=job_context(job,ctx,s)
    if not original:error(403,'Original requester no longer has permission')
    if job.status!='FAILED' or not job.run_id:error(409,'Only a failed workflow can be retried')
    run=owned(s,AgentRun,job.run_id,oid);checkpoint=dict(run.result)
    if checkpoint.get('analysis_fingerprint')!=fingerprint(tool_snapshot(s,oid,job.order_id)):
        stale(job,run);return job_progress(job,s)
    retries=checkpoint.get('manual_retries',0)
    if retries>=2:error(409,'Manual retry limit reached')
    checkpoint.update({'manual_retries':retries+1,'attempts':0})
    checkpoint.pop('next_attempt_at',None);checkpoint.pop('last_error',None);checkpoint.pop('failed_tool',None);checkpoint.pop('last_failure_at',None)
    run.result=checkpoint;run.status='RUNNING';job.status='QUEUED';job.completed_at=None
    audit(s,ctx,'workflow.retry_requested',{'job_id':job.id,'manual_retries':retries+1})
    return job_progress(job,s)

@app.post(P+'/workflow-jobs/{job_id}/process')
def process(job_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo: error(403,'Demo organizations only')
    job=owned(s,WorkflowJob,job_id,oid)
    original=job_context(job,ctx,s)
    if not original:
        stale(job,s.get(AgentRun,job.run_id) if job.run_id else None);return job_progress(job,s)
    return advance(job,original,s)

@app.post(P+'/workflow-jobs/{job_id}/drain')
def drain(job_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    """Advance a bounded number of read-only steps without an always-on worker.

    Each step is committed independently under the organization lock. A later
    failure or disconnected client cannot undo an earlier durable checkpoint.
    """
    guard(ctx,PLAN)
    oid=ctx[1].org_id
    actor_id=ctx[0].id
    deadline=time.monotonic()+15
    result=None
    for _ in range(6):
        org=lock_org(s,oid)
        member=s.scalar(select(Membership).where(Membership.org_id==oid,Membership.user_id==actor_id))
        actor=s.get(User,actor_id)
        if not actor or not member or member.role not in PLAN:error(403,'Current requester no longer has permission')
        if not org.demo:error(403,'Demo organizations only')
        job=owned(s,WorkflowJob,job_id,oid)
        original=job_context(job,(actor,member),s)
        if not original:
            stale(job,s.get(AgentRun,job.run_id) if job.run_id else None)
            result=job_progress(job,s)
        else:
            result=advance(job,original,s)
        s.commit()
        if result['status']!='QUEUED' or (result['next_attempt_at'] or 0)>now() or time.monotonic()>=deadline:break
    return result

@app.post(P+'/workflow-events/process')
def events(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function"),locale:str="en"):
    if locale not in LOCALES:error(422,"Unsupported locale")
    guard(ctx,PLAN);oid=ctx[1].org_id;lock_org(s,oid)
    pending=s.scalars(select(DomainEvent).where(DomainEvent.org_id==oid,DomainEvent.status=='PENDING').order_by(DomainEvent.created_at,DomainEvent.id).limit(100)).all()
    if not pending:return {'events_processed':0,'queued':[]}
    from .operations import detect
    incidents=detect(ctx,s)
    result=enqueue(ctx,s,locale)
    result['new_disruptions']=incidents['created']
    from .monitoring import refresh
    result['monitoring']=refresh(s,ctx)
    for event in pending:event.status='PROCESSED';event.processed_at=now()
    return {'events_processed':len(pending),**result}
MODELS.update({'workflow_jobs':WorkflowJob,'domain_events':DomainEvent})
