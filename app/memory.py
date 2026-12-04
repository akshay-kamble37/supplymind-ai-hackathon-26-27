"""Private bounded conversational history. Business evidence stays in agent runs."""
from fastapi import Depends
from sqlalchemy import select,func,delete
from pydantic import Field
from .db import *
from .main import app,P,db,org_context,lock_org,owned,output,audit,error,Schema
from .intelligence import CopilotInput,analyze
class ConversationInput(Schema):
    title:str=Field(min_length=1,max_length=120)
def private(s,ctx,id):
    row=owned(s,Conversation,id,ctx[1].org_id)
    if row.owner_id!=ctx[0].id:error(404,'Conversation not found')
    return row
@app.post(P+'/conversations',status_code=201)
def create(data:ConversationInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id;lock_org(s,oid)
    row=Conversation(org_id=oid,owner_id=ctx[0].id,title=data.title);s.add(row);s.flush();return output(row)
@app.get(P+'/conversations')
def list_conversations(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    return [output(x) for x in s.scalars(select(Conversation).where(Conversation.org_id==ctx[1].org_id,Conversation.owner_id==ctx[0].id).order_by(Conversation.created_at.desc()).limit(100))]
@app.get(P+'/conversations/{id}')
def get(id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    row=private(s,ctx,id)
    turns=s.scalars(select(ConversationTurn).where(ConversationTurn.org_id==row.org_id,ConversationTurn.conversation_id==id).order_by(ConversationTurn.sequence)).all()
    return {'conversation':output(row),'turns':[output(owned(s,AgentRun,x.run_id,row.org_id)) for x in turns]}
@app.post(P+'/conversations/{id}/turn')
def turn(id:str,data:CopilotInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id;lock_org(s,oid);row=private(s,ctx,id)
    sequence=s.scalar(select(func.coalesce(func.max(ConversationTurn.sequence),0)).where(ConversationTurn.org_id==oid,ConversationTurn.conversation_id==id))+1
    if sequence>50:error(409,'Conversation limit reached; start a new conversation')
    previous=s.scalars(select(ConversationTurn).where(ConversationTurn.org_id==oid,ConversationTurn.conversation_id==id,ConversationTurn.created_at>=now()-90*86400).order_by(ConversationTurn.sequence.desc()).limit(5)).all()
    history=[]
    for link in reversed(previous):
        prior=owned(s,AgentRun,link.run_id,oid)
        if prior.user_id==ctx[0].id and prior.order_id==data.order_id and prior.status=='COMPLETED':
            history.append({'request':prior.request[:400],'tools':prior.result.get('selected_tools',[]),'summary':prior.result.get('summary',{})})
    run=analyze(data,ctx,s,history)
    s.add(ConversationTurn(org_id=oid,conversation_id=id,run_id=run['id'],sequence=sequence));s.flush()
    return {'sequence':sequence,'run':run}
@app.post(P+'/conversations/{id}/clear')
def clear(id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    lock_org(s,ctx[1].org_id);row=private(s,ctx,id)
    s.execute(delete(ConversationTurn).where(ConversationTurn.org_id==row.org_id,ConversationTurn.conversation_id==id))
    s.delete(row)
    # Retain required business audit records; clearing a thread does not erase them.
    return {'conversation_cleared':True,'business_audit_retained':True,'context_policy':'Only five recent same-order completed turns within 90 days are supplied to the optional local model.'}
