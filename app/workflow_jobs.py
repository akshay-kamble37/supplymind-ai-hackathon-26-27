"""Durable job queue for deterministic, read-only analysis.

No automatic financial actions. Explicit authenticated processing is supported
on free hosting; a separately operated worker may be added later.
"""
from fastapi import Depends
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,guard,lock_org,owned,output,audit,error,PLAN,MODELS,snapshot,fingerprint
from .intelligence import copilot,CopilotInput

@app.post(P+'/workflow-jobs/enqueue')
def enqueue(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo: error(403,'Demo organizations only')
    items=[]
    orders=s.scalars(select(Order).where(Order.org_id==oid,Order.status=='OPEN').order_by(Order.id).limit(100)).all()
    for order in orders:
        snap=snapshot(s,oid,order.id)
        if sum(x['quantity']-x['reserved'] for x in snap['stock'])>=order.quantity: continue
        digest=fingerprint(snap)
        prior=s.scalar(select(WorkflowJob).where(WorkflowJob.org_id==oid,WorkflowJob.order_id==order.id,WorkflowJob.workflow=='recovery',WorkflowJob.snapshot_hash==digest))
        if prior: continue
        row=WorkflowJob(org_id=oid,order_id=order.id,requested_by=ctx[0].id,workflow='recovery',status='QUEUED',snapshot_hash=digest)
        s.add(row);s.flush();items.append(row.id)
    audit(s,ctx,'workflow.enqueued',{'ids':items});return {'queued':items,'external_commitments':False}
@app.post(P+'/workflow-jobs/{job_id}/process')
def process(job_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo: error(403,'Demo organizations only')
    job=owned(s,WorkflowJob,job_id,oid)
    if job.status in ('COMPLETED','STALE','FAILED'): return output(job)
    if job.status!='QUEUED': error(409,'Job not queued')
    if fingerprint(snapshot(s,oid,job.order_id))!=job.snapshot_hash:
        job.status='STALE'
    else:
        run=copilot(CopilotInput(order_id=job.order_id,workflow='recovery',message='Inventory shortage event: analyze recovery options',locale='en'),ctx,s)
        job.run_id=run['id'];job.status='COMPLETED' if run['status']=='COMPLETED' else 'FAILED'
    job.completed_at=now();audit(s,ctx,'workflow.processed',{'id':job.id,'status':job.status});return output(job)
MODELS.update({'workflow_jobs':WorkflowJob})
