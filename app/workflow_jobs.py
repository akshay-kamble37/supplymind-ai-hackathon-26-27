"""Durable job queue for deterministic, read-only analysis.

No automatic financial actions. Explicit authenticated processing is supported
on free hosting; a separately operated worker may be added later.
"""
from fastapi import Depends
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,guard,lock_org,owned,output,audit,error,PLAN,MODELS,snapshot,fingerprint
from .intelligence import copilot,CopilotInput,TEMPLATES,run_graph
from .main import tool_snapshot
import time

@app.post(P+'/workflow-jobs/enqueue')
def enqueue(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo: error(403,'Demo organizations only')
    items=[]
    orders=s.scalars(select(Order).where(Order.org_id==oid,Order.status=='OPEN').order_by(Order.id).limit(100)).all()
    for order in orders:
        snap=snapshot(s,oid,order.id)
        reported=s.scalar(select(Disruption.id).where(Disruption.org_id==oid,Disruption.order_id==order.id,Disruption.status=='OPEN').limit(1))
        if sum(x['quantity']-x['reserved'] for x in snap['stock'])>=order.quantity and not reported: continue
        digest=fingerprint(snap)
        prior=s.scalar(select(WorkflowJob).where(WorkflowJob.org_id==oid,WorkflowJob.order_id==order.id,WorkflowJob.workflow=='recovery',WorkflowJob.snapshot_hash==digest))
        if prior: continue
        row=WorkflowJob(org_id=oid,order_id=order.id,requested_by=ctx[0].id,workflow='recovery',status='QUEUED',snapshot_hash=digest)
        s.add(row);s.flush();items.append(row.id)
    audit(s,ctx,'workflow.enqueued',{'ids':items});return {'queued':items,'external_commitments':False}
def advance(job,ctx,s):
    oid=ctx[1].org_id
    if job.status in ('COMPLETED','STALE','FAILED'): return output(job)
    if job.status!='QUEUED': error(409,'Job not queued')
    if fingerprint(snapshot(s,oid,job.order_id))!=job.snapshot_hash:
        job.status='STALE';job.completed_at=now()
        if job.run_id:
            run=owned(s,AgentRun,job.run_id,oid);run.status='STALE'
        return output(job)
    selected=TEMPLATES[job.workflow]
    run=owned(s,AgentRun,job.run_id,oid) if job.run_id else None
    if not run:
        run=AgentRun(org_id=oid,order_id=job.order_id,user_id=ctx[0].id,request='Inventory shortage event: analyze recovery options',locale='en',status='RUNNING',result={'events':[],'next_index':0,'attempts':0,'workflow':job.workflow,'selected_tools':selected,'snapshot_fingerprint':job.snapshot_hash,'mode':'checkpointed_deterministic_langgraph','external_commitments':False})
        s.add(run);s.flush();job.run_id=run.id
    checkpoint=dict(run.result);index=checkpoint['next_index'];events=list(checkpoint['events'])
    if index>=len(selected):error(409,'Invalid checkpoint')
    try:
        start=time.monotonic()
        step=run_graph([selected[index]],tool_snapshot(s,oid,job.order_id))
        for event in step:event['duration_ms']=round((time.monotonic()-start)*1000,3)
        events.extend(step);index+=1
        checkpoint.update({'events':events,'next_index':index,'attempts':0})
        checkpoint.pop('last_error',None)
        if index==len(selected):
            run.status='COMPLETED';job.status='COMPLETED';job.completed_at=now()
        audit(s,ctx,'workflow.step_completed',{'job_id':job.id,'index':index,'tool':selected[index-1]})
    except Exception as exc:
        attempts=checkpoint.get('attempts',0)+1
        checkpoint.update({'attempts':attempts,'last_error':type(exc).__name__})
        if attempts>=3:run.status='FAILED';job.status='FAILED';job.completed_at=now()
        audit(s,ctx,'workflow.step_failed',{'job_id':job.id,'attempts':attempts,'error_type':type(exc).__name__})
    run.result=checkpoint
    return output(job)

@app.post(P+'/workflow-jobs/{job_id}/process')
def process(job_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo: error(403,'Demo organizations only')
    job=owned(s,WorkflowJob,job_id,oid)
    if job.requested_by!=ctx[0].id and ctx[1].role!='admin':error(403,'Only requester or administrator can process')
    # Keep approval identity bound to the requesting member.
    actor=s.get(User,job.requested_by)
    member=s.scalar(select(Membership).where(Membership.org_id==oid,Membership.user_id==job.requested_by))
    if not actor or not member or member.role not in PLAN:
        job.status='STALE';job.completed_at=now();return output(job)
    return advance(job,(actor,member),s)

@app.post(P+'/workflow-events/process')
def events(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;lock_org(s,oid)
    pending=s.scalars(select(DomainEvent).where(DomainEvent.org_id==oid,DomainEvent.status=='PENDING').order_by(DomainEvent.created_at,DomainEvent.id).limit(100)).all()
    if not pending:return {'events_processed':0,'queued':[]}
    from .operations import detect
    incidents=detect(ctx,s)
    result=enqueue(ctx,s)
    result['new_disruptions']=incidents['created']
    from .monitoring import refresh
    result['monitoring']=refresh(s,ctx)
    for event in pending:event.status='PROCESSED';event.processed_at=now()
    return {'events_processed':len(pending),**result}
MODELS.update({'workflow_jobs':WorkflowJob,'domain_events':DomainEvent})
