"""Read-only MCP credentials scoped to one user and organization."""
import secrets
from fastapi import Depends,Request
from pydantic import Field
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,owned,lock_org,guard,audit,digest,error,Schema,ToolInput,tool_execute,require_verified
from .tools import metadata
from .knowledge import search,SearchInput
class IssueInput(Schema):
    name:str=Field(min_length=1,max_length=120)
    lifetime_minutes:int=Field(default=60,ge=5,le=480)
def public(row):return {k:v for k,v in {c.name:getattr(row,c.name) for c in row.__table__.columns}.items() if k!='token_hash'}
@app.post(P+'/mcp-credentials',status_code=201)
def issue(data:IssueInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id;lock_org(s,oid)
    token=secrets.token_urlsafe(32)
    row=McpCredential(org_id=oid,user_id=ctx[0].id,token_hash=digest(token),name=data.name,expires=now()+data.lifetime_minutes*60)
    s.add(row);s.flush();audit(s,ctx,'mcp.credential_issued',{'id':row.id})
    return {'credential':public(row),'token':token,'scope':'read_only','display_once':True}
@app.get(P+'/mcp-credentials')
def list_credentials(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    return [public(x) for x in s.scalars(select(McpCredential).where(McpCredential.org_id==ctx[1].org_id,McpCredential.user_id==ctx[0].id).order_by(McpCredential.created_at.desc()).limit(100))]
@app.post(P+'/mcp-credentials/{id}/revoke')
def revoke(id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id;lock_org(s,oid);row=owned(s,McpCredential,id,oid)
    if row.user_id!=ctx[0].id and ctx[1].role!='admin':error(404,'Credential not found')
    row.revoked_at=now();audit(s,ctx,'mcp.credential_revoked',{'id':row.id});return public(row)
def authenticate(org_id:str,request:Request,s=Depends(db,scope="function")):
    header=request.headers.get('authorization','')
    if not header.startswith('Bearer ') or len(header)>150:error(401,'MCP credential required')
    row=s.scalar(select(McpCredential).where(McpCredential.org_id==org_id,McpCredential.token_hash==digest(header[7:])))
    if not row or row.revoked_at is not None or row.expires<=now():error(401,'Invalid or expired MCP credential')
    u=s.get(User,row.user_id);m=s.scalar(select(Membership).where(Membership.org_id==org_id,Membership.user_id==row.user_id))
    if not u or not m:error(401,'Membership unavailable')
    require_verified(u)
    return (u,m)
@app.get(P+'/mcp/tools')
def list_tools(ctx=Depends(authenticate,scope="function")):return metadata()
@app.post(P+'/mcp/analyze')
def analyze(data:ToolInput,ctx=Depends(authenticate,scope="function"),s=Depends(db,scope="function")):return tool_execute(data,ctx,s)
@app.post(P+'/mcp/knowledge')
def knowledge(data:SearchInput,ctx=Depends(authenticate,scope="function"),s=Depends(db,scope="function")):
    if data.semantic or data.hybrid:error(403,'MCP retrieval is lexical only')
    return search(data,ctx,s)
