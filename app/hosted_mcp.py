"""Optional authenticated, read-only MCP Streamable HTTP transport.

Uses the existing API service and database, no separate paid service.
Native clients send a short-lived scoped bearer credential on every request.
No browser-origin requests, no session sharing, no write tools.
"""
import os,json
from contextlib import asynccontextmanager
from sqlalchemy import select
from starlette.requests import Request
from starlette.responses import JSONResponse,Response
from starlette.concurrency import run_in_threadpool
from fastapi import HTTPException
from mcp.server.fastmcp import FastMCP,Context
from mcp.server.transport_security import TransportSecuritySettings
from .db import Session,McpCredential,Membership,User,now,engine
from .main import digest,require_verified,ToolInput,tool_execute
from .tools import metadata,OrderArgs
from .knowledge import search,SearchInput
from .auth_limits import consume_key

def principal(s,header):
    if not header.startswith('Bearer ') or len(header)>150:raise HTTPException(401,'Scoped bearer credential required')
    row=s.scalar(select(McpCredential).where(McpCredential.token_hash==digest(header[7:])))
    if not row or row.revoked_at is not None or row.expires<=now():raise HTTPException(401,'Invalid or expired credential')
    member=s.scalar(select(Membership).where(Membership.org_id==row.org_id,Membership.user_id==row.user_id))
    actor=s.get(User,row.user_id)
    if not member or not actor:raise HTTPException(401,'Membership unavailable')
    require_verified(actor)
    return actor,member

def authenticate(header):
    with Session() as s:principal(s,header)

def run_tool(name,order_id,header):
    with Session.begin() as s:
        if engine.dialect.name=='sqlite':
            from sqlalchemy import text
            s.execute(text('BEGIN IMMEDIATE'))
        ctx=principal(s,header)
        return tool_execute(ToolInput(name=name,arguments=OrderArgs(order_id=order_id)),ctx,s)

def lookup(query,header):
    with Session.begin() as s:
        ctx=principal(s,header)
        return search(SearchInput(query=query),ctx,s)

def context_header(ctx):
    request=ctx.request_context.request
    if request is None:raise ValueError('Authenticated HTTP request required')
    return request.headers.get('authorization','')

def build():
    hosts=[x.strip() for x in os.getenv('MCP_ALLOWED_HOSTS','supplymind-ai-hackathon-26-27.onrender.com,localhost:*,127.0.0.1:*,testserver').split(',') if x.strip()]
    server=FastMCP('SupplyMind AI',stateless_http=True,json_response=True,streamable_http_path='/',transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True,allowed_hosts=hosts,allowed_origins=[]))
    def register(name,description):
        async def handler(order_id:str,ctx:Context)->dict:
            try:return await run_in_threadpool(run_tool,name,order_id,context_header(ctx))
            except HTTPException as exc:raise ValueError(str(exc.detail)) from None
        server.add_tool(handler,name=name,description=description)
    for item in metadata():register(item['name'],item['description'])
    @server.tool()
    async def search_knowledge(query:str,ctx:Context)->dict:
        """Retrieve organization document evidence; lexical search only."""
        try:return await run_in_threadpool(lookup,query,context_header(ctx))
        except HTTPException as exc:raise ValueError(str(exc.detail)) from None
    @server.resource('supplymind://tool-registry')
    def registry()->str:return json.dumps(metadata(),ensure_ascii=False)
    transport=server.streamable_http_app()
    async def secured(scope,receive,send):
        if scope['type']!='http':return await transport(scope,receive,send)
        request=Request(scope)
        async def reject(status,msg,headers=None):
            await JSONResponse({'detail':msg},status_code=status,headers={'Cache-Control':'no-store',**(headers or {})})(scope,receive,send)
        if request.headers.get('origin'):return await reject(403,'Browser origins are not accepted by this endpoint')
        # This stateless service does not provide a standalone SSE stream.
        if request.method not in ('POST',):
            return await reject(405,'Use Streamable HTTP POST',{'Allow':'POST'})
        header=request.headers.get('authorization','')
        try:
            allowed,retry=await run_in_threadpool(consume_key,'mcp-peer',request.client.host if request.client else 'unknown',120,60)
            if not allowed:return await reject(429,'Rate limit exceeded',{'Retry-After':str(retry)})
            await run_in_threadpool(authenticate,header)
            allowed,retry=await run_in_threadpool(consume_key,'mcp-credential',digest(header),60,60)
            if not allowed:return await reject(429,'Rate limit exceeded',{'Retry-After':str(retry)})
        except HTTPException as exc:return await reject(exc.status_code,str(exc.detail),{'WWW-Authenticate':'Bearer'} if exc.status_code==401 else {})
        except Exception:return await reject(503,'MCP authorization temporarily unavailable')
        await transport(scope,receive,send)
    return server,secured
