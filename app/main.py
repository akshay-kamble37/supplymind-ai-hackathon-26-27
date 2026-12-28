import os, hashlib, json, secrets, time, re, logging, urllib.parse, asyncio
from html import escape as html_escape
from contextlib import asynccontextmanager
from pathlib import Path
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError,InvalidHashError
from fastapi import FastAPI, Depends, HTTPException, Request, Response, Query, WebSocket
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, text, func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from .db import *
from .optimizer import optimize
from .notification_service import approval_requested,status_changed
from .auth_limits import LIMITS, consume, ACCOUNT_LIMITS, consume_account,consume_key
from starlette.concurrency import run_in_threadpool

log=logging.getLogger('supplymind.api')
PH=PasswordHasher(); DUMMY=PH.hash('not-a-real-password'); COOKIE='supplymind_session'; TTL=8*3600
ROLES={'admin','manager','procurement','warehouse','logistics','finance','auditor'}
WRITE={'admin','manager','procurement','warehouse','logistics'}; APPROVE={'admin','finance'}; PLAN={'admin','manager','procurement'}
PROD=os.getenv('APP_ENV')=='production'
HOSTED=os.getenv('RENDER','').lower()=='true' or os.getenv('APP_ENV')=='hosted_demo'
def account_email_configured():
 provider=os.getenv('ACCOUNT_EMAIL_PROVIDER','smtp')
 if os.getenv('ENABLE_ACCOUNT_EMAIL','false').lower()!='true':return False
 if provider=='resend':return all(os.getenv(x) for x in ('RESEND_API_KEY','SMTP_FROM'))
 return provider=='smtp' and all(os.getenv(x) for x in ('SMTP_HOST','SMTP_USER','SMTP_PASSWORD','SMTP_FROM'))
if os.getenv('REQUIRE_VERIFIED_EMAIL','false').lower()=='true' and not account_email_configured():raise RuntimeError('Email verification requires configured account email delivery')
if PROD: raise RuntimeError('Pilot release: production disabled until identity verification, rate limiting, PostgreSQL tests and security review are complete')
@asynccontextmanager
async def lifespan(app):
 import asyncio
 from contextlib import AsyncExitStack
 if not HOSTED and not PROD: Base.metadata.create_all(engine)
 async with AsyncExitStack() as stack:
  if os.getenv('ENABLE_HOSTED_MCP','false').lower()=='true':
   from .hosted_mcp import build
   from starlette.routing import Mount
   server,transport=build()
   route=Mount('/mcp',app=transport);app.router.routes.append(route)
   stack.callback(app.router.routes.remove,route)
   await stack.enter_async_context(server.session_manager.run())
  if os.getenv('ENABLE_EMBEDDED_WORKER','false').lower()=='true':
   if engine.dialect.name!='postgresql':raise RuntimeError('Embedded worker requires PostgreSQL')
   from .worker import serve
   stop=asyncio.Event();app.state.worker_status={'state':'STARTING','last_tick':None}
   task=asyncio.create_task(serve(stop,app.state.worker_status))
   async def stop_worker():
    stop.set();await task
   stack.push_async_callback(stop_worker)
  yield

app=FastAPI(title='SupplyMind AI',version='0.1.0',lifespan=lifespan)
STATIC=Path(__file__).parent/'static'
app.mount('/static',StaticFiles(directory=STATIC),name='static')
_HOME_CACHE:dict[str,tuple[tuple[int,int],str]]={}
@app.api_route('/',methods=['GET','HEAD'],include_in_schema=False)
def home():
 # Asset fingerprints prevent mixed old/new frontend bundles after deployment.
 # Cache by file (mtime_ns, size) to avoid re-reading and hashing on every request.
 index_path=STATIC/'index.html'
 js_path=STATIC/'app.js'
 css_path=STATIC/'style.css'
 sig=tuple((p.stat().st_mtime_ns,p.stat().st_size) for p in (index_path,js_path,css_path))
 cached=_HOME_CACHE.get('html')
 if not cached or cached[0]!=sig:
  html=index_path.read_text(encoding='utf-8')
  for filename,fpath in (('app.js',js_path),('style.css',css_path)):
   fp=hashlib.sha256(fpath.read_bytes()).hexdigest()[:16]
   html=html.replace('/static/'+filename,'/static/'+filename+'?v='+fp)
  _HOME_CACHE['html']=(sig,html)
 else:
  html=cached[1]
 return HTMLResponse(html,headers={'Cache-Control':'no-store'})
@app.get('/api/v1/ui-version')
def ui_version():
 return {'workspace':'0.3.1','commit':os.getenv('RENDER_GIT_COMMIT','')[:12],'assets':{f:hashlib.sha256((STATIC/f).read_bytes()).hexdigest()[:16] for f in ('app.js','style.css')}}
def error(code,msg): raise HTTPException(code,msg)
@app.middleware('http')
async def security(request,call_next):
 if request.url.path.startswith('/api/') and not request.url.path.startswith('/api/v1/integrations/') and request.method not in {'GET','HEAD','OPTIONS'} and request.headers.get('x-supplymind-request')!='1':
  return JSONResponse({'detail':'Missing request protection header'},403)
 if request.method=='POST' and request.url.path in LIMITS:
  try:
   allowed,retry_after=await run_in_threadpool(consume,request.url.path,request.client.host if request.client else 'unknown')
   if allowed and request.url.path in ACCOUNT_LIMITS:
    try: payload=await request.json()
    except (ValueError,UnicodeError): payload=None
    identifier=payload.get('email') if isinstance(payload,dict) else None
    if isinstance(identifier,str) and 0<len(identifier)<=254:
     allowed,retry_after=await run_in_threadpool(consume_account,request.url.path,identifier)
  except SQLAlchemyError:
   return JSONResponse({'detail':'Authentication temporarily unavailable'},503,headers={'Cache-Control':'no-store'})
  if not allowed:
   return JSONResponse({'detail':'Too many authentication requests; try again later'},429,headers={'Retry-After':str(retry_after),'Cache-Control':'no-store'})
 # Limit expensive business operations before entering the tenant transaction.
 if request.method=='POST' and request.url.path.startswith('/api/v1/organizations/'):
  route=request.url.path.split('/')[5:]
  heavy=bool(route and route[0] in {'copilot','agent-team','integrated-planning','integrated-plans','portfolio','digital-simulations','knowledge','tools','action-tools','conversations','workflow-jobs','intelligence','localization'})
  identity=request.cookies.get(COOKIE,'')
  if identity:
   try:
    allowed,retry=await run_in_threadpool(consume_key,'business-heavy' if heavy else 'business-write',identity,60 if heavy else 180,60)
   except SQLAlchemyError:
    return JSONResponse({'detail':'Business service temporarily unavailable'},503,headers={'Cache-Control':'no-store'})
   if not allowed:return JSONResponse({'detail':'Request limit reached; retry later'},429,headers={'Retry-After':str(retry),'Cache-Control':'no-store'})
 response=await call_next(request)
 response.headers['Permissions-Policy']='camera=(), microphone=(), geolocation=(), payment=()'
 if HOSTED: response.headers['Strict-Transport-Security']='max-age=31536000'
 response.headers['X-Content-Type-Options']='nosniff'; response.headers['X-Frame-Options']='DENY'; response.headers['Referrer-Policy']='same-origin'
 response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; media-src 'self' data: blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
 if request.url.path.startswith(('/api/','/static/')) or request.url.path=='/': response.headers['Cache-Control']='no-store'
 return response
# Bound request bytes before JSON parsing, including chunked bodies.
from .request_bounds import RequestBounds
app.add_middleware(RequestBounds)
# Correlate all API responses, including rate-limit and request-bound failures.
@app.middleware('http')
async def observe_request(request,call_next):
 correlation=uid()
 request.state.request_id=correlation
 started=time.monotonic()
 try:
  response=await call_next(request)
 except Exception as exc:
  log.error('request_failure request_id=%s error_type=%s',correlation,type(exc).__name__)
  response=JSONResponse({'detail':'Internal service error','code':'INTERNAL_ERROR','request_id':correlation},500)
 response.headers['X-Request-ID']=correlation
 if response.status_code>=400: response.headers['Cache-Control']='no-store'
 log.info('request_id=%s method=%s status=%s duration_ms=%s',correlation,request.method,response.status_code,round((time.monotonic()-started)*1000,2))
 return response

from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError

ERROR_CODES={400:'BAD_REQUEST',401:'AUTHENTICATION_REQUIRED',403:'FORBIDDEN',404:'NOT_FOUND',405:'METHOD_NOT_ALLOWED',409:'CONFLICT',413:'PAYLOAD_TOO_LARGE',422:'VALIDATION_ERROR',429:'RATE_LIMITED',503:'SERVICE_UNAVAILABLE'}

@app.exception_handler(StarletteHTTPException)
async def http_error(request,exc):
 response=await http_exception_handler(request,exc)
 if not request.url.path.startswith('/api/'):return response
 return JSONResponse({'detail':exc.detail,'code':ERROR_CODES.get(exc.status_code,'HTTP_ERROR'),'request_id':getattr(request.state,'request_id',None)},status_code=exc.status_code,headers=exc.headers)

@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
 if not request.url.path.startswith('/api/'):return await request_validation_exception_handler(request,exc)
 # Do not reflect submitted passwords, credentials or arbitrary input values.
 issues=[{'loc':list(e['loc']),'msg':e['msg'],'type':e['type']} for e in exc.errors()]
 return JSONResponse({'detail':issues,'code':'VALIDATION_ERROR','request_id':getattr(request.state,'request_id',None)},422)

@app.exception_handler(IntegrityError)
async def conflict(request,exc):
 return JSONResponse({'detail':'Conflicting or invalid record','code':'RECORD_CONFLICT','request_id':getattr(request.state,'request_id',None)},409)
@app.exception_handler(SQLAlchemyError)
async def db_error(request,exc):
 correlation=getattr(request.state,'request_id',None)
 log.warning('database_failure request_id=%s error_type=%s',correlation,type(exc).__name__)
 return JSONResponse({'detail':'Database operation unavailable','code':'DATABASE_UNAVAILABLE','request_id':correlation},503)
def db(request:Request):
 with Session() as s:
  try:
   if URL.startswith('sqlite') and request.method not in {'GET','HEAD','OPTIONS'}: s.execute(text('BEGIN IMMEDIATE'))
   yield s
   s.commit()
  except Exception:
   s.rollback(); raise

def digest(value): return hashlib.sha256(value.encode()).hexdigest()
def email(value):
 value=value.strip().lower()
 if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',value): error(422,'Invalid email')
 return value
def login_cookie(s,u,response,same_site='strict'):
 token=secrets.token_urlsafe(32); s.add(LoginSession(token_hash=digest(token),user_id=u.id,expires=now()+TTL)); s.flush()
 if same_site not in ('strict','lax'): raise ValueError('Unsupported session cookie policy')
 response.set_cookie(COOKIE,token,max_age=TTL,httponly=True,secure=(PROD or HOSTED),samesite=same_site,path='/')
def user(request:Request,s=Depends(db,scope="function")):
 token=request.cookies.get(COOKIE,'')
 if not token: error(401,'Sign in required')
 sess=s.get(LoginSession,digest(token))
 if not sess or sess.expires<=now(): error(401,'Sign in required')
 u=s.get(User,sess.user_id)
 if not u: error(401,'Sign in required')
 return u

def require_verified(u):
 if os.getenv('REQUIRE_VERIFIED_EMAIL','false').lower()=='true' and u.email_verified_at is None:error(403,'Verify your email before accessing organization records')

def org_context(org_id:str, request:Request, u=Depends(user,scope="function"),s=Depends(db,scope="function")):
 require_verified(u)
 m=s.scalar(select(Membership).where(Membership.user_id==u.id,Membership.org_id==org_id))
 if not m: error(404,'Organization not found')
 if request.method not in {'GET','HEAD','OPTIONS'}:
  lock_org(s,org_id)
  m=s.scalar(select(Membership).where(Membership.user_id==u.id,Membership.org_id==org_id).execution_options(populate_existing=True))
  if not m:error(404,'Organization not found')
 return (u,m)
def guard(ctx,roles):
 if ctx[1].role not in roles: error(403,'Insufficient permission')
def lock_org(s,org_id):
 o=s.scalar(select(Organization).where(Organization.id==org_id).with_for_update())
 if not o: error(404,'Organization not found')
 return o
def owned(s,model,id,org_id):
 obj=s.scalar(select(model).where(model.id==id,model.org_id==org_id))
 if not obj: error(404,'Record not found')
 return obj
def rows(s,model,org_id): return list(s.scalars(select(model).where(model.org_id==org_id).order_by(model.id)))
EVENT_ACTIONS={'inventory.created','inventory.updated','inventory.reserved','inventory.released','offer.created','offer.updated','offer.minimum_order_updated','supplier.updated','order.created','budget.updated','disruption.ticket_created','operation.execute','demo.seeded','extended_demo.seeded'}
def audit(s,ctx,action,detail):
 s.add(Audit(org_id=ctx[1].org_id,actor_id=ctx[0].id,action=action,detail=detail))
 if action in EVENT_ACTIONS:
  event_id=uid()
  s.add(DomainEvent(id=event_id,org_id=ctx[1].org_id,actor_id=ctx[0].id,event_type=action,payload=detail))
  # Store a privacy-minimized event envelope in the same transaction.
  s.add(IntegrationOutbox(org_id=ctx[1].org_id,event_type=action,destination='n8n',payload={'event_id':event_id,'organization_id':ctx[1].org_id,'event_type':action,'occurred_at':now()},idempotency_key='domain-event:'+event_id,status='PENDING',attempts=0,next_attempt_at=now(),created_at=now()))
def output(obj):
 values={column.name:getattr(obj,column.name) for column in obj.__table__.columns}
 if obj.__table__.name=='agent_runs' and isinstance(values.get('result'),dict):
  result=dict(values['result'])
  checkpoint=result.pop('native_checkpoint',None)
  result['checkpoint_available']=bool(checkpoint)
  values['result']=result
 return values
class Schema(BaseModel): model_config=ConfigDict(extra='forbid')
class Register(Schema):
 email:str=Field(max_length=254); name:str=Field(min_length=1,max_length=120); password:str=Field(min_length=12,max_length=128)
class Login(Schema): email:str=Field(max_length=254); password:str=Field(min_length=1,max_length=128)
class OrgInput(Schema): name:str=Field(min_length=1,max_length=120); budget_paise:int=Field(ge=0,le=10**14); demo:bool=True
class InviteInput(Schema): email:str=Field(max_length=254); role:str
class TokenInput(Schema): token:str=Field(min_length=20,max_length=128)
class ProductInput(Schema): name:str=Field(min_length=1,max_length=120); sku:str=Field(min_length=1,max_length=60)
class NameInput(Schema): name:str=Field(min_length=1,max_length=120)
class StockInput(Schema): product_id:str; warehouse_id:str; quantity:int=Field(ge=0,le=10**7)
class OfferInput(Schema): supplier_id:str; product_id:str; price_paise:int=Field(gt=0,le=10**10); capacity:int=Field(ge=0,le=10**7); lead_days:int=Field(ge=0,le=3650)
class CustomerInput(Schema):
 name:str=Field(min_length=1,max_length=120); code:str=Field(min_length=1,max_length=60)
class CustomerUpdate(CustomerInput):
 active:bool=True
class OrderInput(Schema):
 customer:str|None=Field(default=None,min_length=1,max_length=120); customer_id:str|None=None
 product_id:str; quantity:int=Field(gt=0,le=10**7); deadline_days:int=Field(gt=0,le=3650)
class PlanInput(Schema): order_id:str
class ScenarioInput(Schema): order_id:str; quantity:int|None=Field(default=None,gt=0,le=10**7); deadline_days:int|None=Field(default=None,gt=0,le=3650); budget_paise:int|None=Field(default=None,ge=0,le=10**14)
@app.get('/api/v1/health/live')
def live(): return {'status':'ok','version':'0.1.0'}
@app.get('/api/v1/health/ready')
def ready(request:Request,s=Depends(db,scope="function")):
 s.execute(text('SELECT 1'))
 if HOSTED:
  if engine.dialect.name!='postgresql': error(503,'Hosted demo requires PostgreSQL')
  revision=s.scalar(text('SELECT version_num FROM alembic_version'))
  if revision!='0019_google_identity': error(503,'Database schema upgrade required')
 worker=getattr(request.app.state,'worker_status',None)
 return {'status':'ready','database':engine.dialect.name,'mode':'hosted_demo' if HOSTED else 'local_demo','worker_state':worker.get('state') if worker else 'DISABLED','mcp_active':any(getattr(route,'path',None)=='/mcp' for route in request.app.router.routes)}
@app.post('/api/v1/auth/register',status_code=201)
def register(data:Register,response:Response,s=Depends(db,scope="function")):
 u=User(email=email(data.email),name=data.name,password_hash=PH.hash(data.password)); s.add(u); s.flush(); login_cookie(s,u,response); return {'id':u.id,'name':u.name,'email':u.email}
@app.post('/api/v1/auth/login')
def login(data:Login,response:Response,s=Depends(db,scope="function")):
 u=s.scalar(select(User).where(User.email==email(data.email)))
 try: valid=PH.verify(u.password_hash if u else DUMMY,data.password)
 except (VerificationError,InvalidHashError): valid=False
 if not u or not valid: error(401,'Invalid email or password')
 login_cookie(s,u,response); return {'id':u.id,'name':u.name,'email':u.email}
@app.post('/api/v1/auth/logout')
def logout(request:Request,response:Response,s=Depends(db,scope="function")):
 sess=s.get(LoginSession,digest(request.cookies.get(COOKIE,'')))
 if sess: s.delete(sess)
 response.delete_cookie(COOKIE,path='/',secure=(PROD or HOSTED),httponly=True,samesite='strict'); return {'status':'signed_out'}
@app.get('/api/v1/auth/me')
def me(u=Depends(user,scope="function"),s=Depends(db,scope="function")):
 memberships=s.execute(select(Membership,Organization.name).join(Organization,Organization.id==Membership.org_id).where(Membership.user_id==u.id).order_by(Organization.name,Membership.org_id)).all()
 return {'id':u.id,'name':u.name,'email':u.email,'email_verified':u.email_verified_at is not None,'organizations':[{'id':m.org_id,'role':m.role,'name':name} for m,name in memberships]}
@app.post('/api/v1/organizations',status_code=201)
def create_org(data:OrgInput,u=Depends(user,scope="function"),s=Depends(db,scope="function")):
 require_verified(u)
 if not data.demo: error(422,'Only isolated demonstration organizations are enabled')
 o=Organization(**data.model_dump()); s.add(o); s.flush(); m=Membership(org_id=o.id,user_id=u.id,role='admin'); s.add(m); audit(s,(u,m),'organization.created',{'id':o.id}); return output(o)
P='/api/v1/organizations/{org_id}'
@app.post(P+'/invitations',status_code=201)
def invite(data:InviteInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,{'admin'}); oid=ctx[1].org_id; lock_org(s,oid)
 if data.role not in ROLES-{'admin'}: error(422,'Invalid staff role')
 token=secrets.token_urlsafe(32); i=Invitation(org_id=oid,email=email(data.email),role=data.role,token_hash=digest(token),expires=now()+86400); s.add(i); s.flush(); audit(s,ctx,'invitation.created',{'id':i.id,'role':i.role}); return {'token':token,'expires':i.expires,'delivery':'Copy privately to intended staff; email adapter not configured'}
@app.post('/api/v1/invitations/accept')
def accept(data:TokenInput,u=Depends(user,scope="function"),s=Depends(db,scope="function")):
 require_verified(u)
 i=s.scalar(select(Invitation).where(Invitation.token_hash==digest(data.token)).with_for_update())
 if not i or i.used or i.expires<=now() or i.email!=u.email: error(400,'Invalid, expired or mismatched invitation')
 lock_org(s,i.org_id); m=Membership(org_id=i.org_id,user_id=u.id,role=i.role); s.add(m); i.used=True; audit(s,(u,m),'invitation.accepted',{'id':i.id}); return {'org_id':i.org_id,'role':i.role}
def create(s,ctx,model,data,action):
 guard(ctx,WRITE); oid=ctx[1].org_id; lock_org(s,oid)
 for key in ('name','sku','code'):
  if key in data:
   data[key]=data[key].strip()
   if not data[key]: error(422,'Name or code cannot be blank')
 obj=model(org_id=oid,**data); s.add(obj); s.flush(); audit(s,ctx,action,{'id':obj.id}); return output(obj)
@app.post(P+'/products')
def product(data:ProductInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")): guard(ctx,PLAN); return create(s,ctx,Product,data.model_dump(),'product.created')
@app.post(P+'/warehouses')
def warehouse(data:NameInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")): guard(ctx,{'admin','manager','warehouse'}); return create(s,ctx,Warehouse,data.model_dump(),'warehouse.created')
@app.post(P+'/suppliers')
def supplier(data:NameInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")): guard(ctx,PLAN); return create(s,ctx,Supplier,data.model_dump(),'supplier.created')
@app.post(P+'/inventory')
def stock(data:StockInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,{'admin','warehouse','manager'}); oid=ctx[1].org_id; lock_org(s,oid); owned(s,Product,data.product_id,oid); owned(s,Warehouse,data.warehouse_id,oid)
 existing=s.scalar(select(Stock).where(Stock.org_id==oid,Stock.product_id==data.product_id,Stock.warehouse_id==data.warehouse_id))
 if existing:
  if data.quantity<existing.reserved: error(409,'Quantity cannot be less than reservations')
  existing.quantity=data.quantity; audit(s,ctx,'inventory.updated',{'id':existing.id}); return output(existing)
 return create(s,ctx,Stock,data.model_dump(),'inventory.created')
@app.post(P+'/offers')
def offer(data:OfferInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,PLAN); oid=ctx[1].org_id; lock_org(s,oid); owned(s,Supplier,data.supplier_id,oid); owned(s,Product,data.product_id,oid)
 existing=s.scalar(select(Offer).where(Offer.org_id==oid,Offer.supplier_id==data.supplier_id,Offer.product_id==data.product_id))
 if existing:
  for k,v in data.model_dump().items(): setattr(existing,k,v)
  audit(s,ctx,'offer.updated',{'id':existing.id}); return output(existing)
 return create(s,ctx,Offer,data.model_dump(),'offer.created')
@app.post(P+'/customers',status_code=201)
def customer_create(data:CustomerInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,PLAN)
 values=data.model_dump(); values['code']=values['code'].strip().upper(); values['name']=values['name'].strip()
 if not values['code'] or not values['name']: error(422,'Name and code are required')
 return create(s,ctx,Customer,values,'customer.created')
@app.post(P+'/customers/{customer_id}')
def customer_update(customer_id:str,data:CustomerUpdate,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,PLAN); oid=ctx[1].org_id; lock_org(s,oid); c=owned(s,Customer,customer_id,oid)
 code=data.code.strip().upper(); name=data.name.strip()
 if not code or not name: error(422,'Name and code are required')
 c.name=name; c.code=code; c.active=data.active; s.flush()
 audit(s,ctx,'customer.updated',{'id':c.id,'active':c.active}); return output(c)
@app.post(P+'/orders')
def order(data:OrderInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,PLAN); oid=ctx[1].org_id; lock_org(s,oid); owned(s,Product,data.product_id,oid)
 values=data.model_dump()
 if data.customer_id:
  c=owned(s,Customer,data.customer_id,oid)
  if not c.active: error(409,'Customer is inactive')
  values['customer']=c.name
 elif not data.customer or not data.customer.strip(): error(422,'Select a customer or supply a customer name')
 else: values['customer']=data.customer.strip()
 return create(s,ctx,Order,values,'order.created')
@app.post(P+'/demo-seed')
def seed(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 if HOSTED: error(404,'Not available in hosted workspaces')
 guard(ctx,{'admin'}); oid=ctx[1].org_id; o=lock_org(s,oid)
 if not o.demo or rows(s,Product,oid): error(409,'Seed requires empty demonstration organization')
 p=Product(org_id=oid,name='Laptop',sku='LAP-001'); w=Warehouse(org_id=oid,name='Pune warehouse'); s.add_all([p,w]); s.flush(); s.add(Stock(org_id=oid,product_id=p.id,warehouse_id=w.id,quantity=120))
 for name,price,lead in [('Supplier A',3200000,5),('Supplier B',3350000,2),('Supplier C',3100000,7)]:
  sup=Supplier(org_id=oid,name=name); s.add(sup); s.flush(); s.add(Offer(org_id=oid,supplier_id=sup.id,product_id=p.id,price_paise=price,capacity=100,lead_days=lead))
 c=Customer(org_id=oid,name='Fictional electronics retailer',code='DEMO-001'); s.add(c); s.flush()
 order=Order(org_id=oid,customer=c.name,customer_id=c.id,product_id=p.id,quantity=200,deadline_days=3); s.add(order); s.flush(); s.add(Disruption(org_id=oid,order_id=order.id,kind='SUPPLIER_DELAY')); audit(s,ctx,'demo.seeded',{'order_id':order.id}); return {'order_id':order.id}
MODELS={'products':Product,'warehouses':Warehouse,'inventory':Stock,'suppliers':Supplier,'offers':Offer,'customers':Customer,'orders':Order,'disruptions':Disruption,'plans':Plan,'purchases':Purchase,'reservations':Reservation,'shipments':Shipment,'audit':Audit}
def scoped_records(kind,ctx):
 if kind not in MODELS:error(404,'Unknown record type')
 oid=ctx[1].org_id;model=MODELS[kind];stmt=select(model).where(model.org_id==oid)
 if kind in ('audit','domain_events'):guard(ctx,{'admin','auditor','manager'})
 if kind=='agent_runs':stmt=stmt.where(AgentRun.user_id==ctx[0].id)
 if kind=='workflow_jobs':
  guard(ctx,PLAN)
  if ctx[1].role!='admin':stmt=stmt.where(WorkflowJob.requested_by==ctx[0].id)
 return model,stmt
@app.get(P+'/records/{kind}')
def records(kind:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 model,stmt=scoped_records(kind,ctx)
 if kind=='workflow_jobs':stmt=stmt.order_by(WorkflowJob.created_at.desc(),WorkflowJob.id).limit(200)
 else:stmt=stmt.order_by(model.id)
 return [output(x) for x in s.scalars(stmt)]
@app.get(P+'/dashboard')
def dashboard(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 oid=ctx[1].org_id; o=s.get(Organization,oid)
 def count(model,*conditions):
  return select(func.count()).select_from(model).where(model.org_id==oid,*conditions).scalar_subquery()
 expressions={
  'open_orders':count(Order,Order.status=='OPEN'),
  'available_units':select(func.coalesce(func.sum(Stock.quantity-Stock.reserved),0)).where(Stock.org_id==oid).scalar_subquery(),
  'open_disruptions':count(Disruption,Disruption.status.in_(['OPEN','RECOVERY_PLANNED'])),
  'pending_approvals':count(Plan,Plan.status=='AWAITING_APPROVAL')+count(BusinessOperation,BusinessOperation.status=='AWAITING_APPROVAL'),
  'active_shipments':count(Shipment,Shipment.status.in_(['PLANNED','IN_TRANSIT','DELAYED'])),
 }
 metrics=dict(s.execute(select(*(v.label(k) for k,v in expressions.items()))).one()._mapping)
 metrics['available_budget_paise']=o.budget_paise-o.committed_paise
 orders=s.scalars(select(Order).where(Order.org_id==oid,Order.status=='OPEN').order_by(Order.deadline_days,Order.id).limit(5)).all()
 # Combine independent count subqueries into one round trip, preserving each count.
 labels=[(k,v) for k,v in MODELS.items() if k!='audit']
 totals=s.execute(select(*(select(func.count()).select_from(v).where(v.org_id==oid).scalar_subquery().label(k) for k,v in labels))).one()
 return {'organization':o.name,'demo':o.demo,'budget_paise':o.budget_paise,'committed_paise':o.committed_paise,'metrics':metrics,'orders_to_review':[{'id':row.id,'customer':row.customer,'quantity':row.quantity,'deadline_days':row.deadline_days,'status':row.status} for row in orders],'counts':dict(zip((k for k,_ in labels),totals))}
def snapshot(s,oid,order_id):
 o=s.get(Organization,oid); order=owned(s,Order,order_id,oid)
 stocks=[output(x) for x in s.scalars(select(Stock).where(Stock.org_id==oid,Stock.product_id==order.product_id).order_by(Stock.id))]
 offers=[]
 for offer,sup in s.execute(select(Offer,Supplier).join(Supplier,(Supplier.id==Offer.supplier_id)&(Supplier.org_id==oid)).where(Offer.org_id==oid,Offer.product_id==order.product_id).order_by(Offer.id)):
  offers.append({**output(offer),'active':sup.active,'supplier':sup.name})
 from .offer_policies import minimums
 policies=minimums(s,oid,[x['id'] for x in offers])
 for offer in offers:
  minimum=policies.get(offer['id'],{}).get('minimum_order_units',1)
  if minimum>1:offer['minimum_order_units']=minimum
 product=owned(s,Product,order.product_id,oid)
 return {'organization_id':oid,'order':output(order),'product':output(product),'stock':stocks,'offers':offers,'budget_paise':o.budget_paise,'committed_paise':o.committed_paise}
def fingerprint(data): return digest(json.dumps(data,sort_keys=True,separators=(',',':')))
@app.post(P+'/simulations')
def simulate(data:ScenarioInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 oid=ctx[1].org_id; lock_org(s,oid); snap=snapshot(s,oid,data.order_id); baseline=optimize(snap)
 if data.quantity is not None: snap['order']['quantity']=data.quantity
 if data.deadline_days is not None: snap['order']['deadline_days']=data.deadline_days
 if data.budget_paise is not None: snap['budget_paise']=data.budget_paise
 return {'mode':'isolated deterministic what-if calculation','baseline':baseline,'scenario':optimize(snap)}
@app.post(P+'/plans')
def plan(data:PlanInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,PLAN); oid=ctx[1].org_id; lock_org(s,oid); snap=snapshot(s,oid,data.order_id)
 if snap['order']['status']!='OPEN': error(409,'Order already planned')
 if s.scalar(select(ManualReservation.id).where(ManualReservation.org_id==oid,ManualReservation.order_id==data.order_id,ManualReservation.status=='ACTIVE').limit(1)): error(409,'Release manual reservations for this order before generating a recovery plan')
 result=optimize(snap); p=Plan(org_id=oid,order_id=data.order_id,creator_id=ctx[0].id,status='AWAITING_APPROVAL' if result['solver_status']=='OPTIMAL' else 'INFEASIBLE',fingerprint=fingerprint(snap),proposal=result,expires=now()+3600); s.add(p); s.flush(); audit(s,ctx,'plan.generated',{'id':p.id,'solver_status':result['solver_status']})
 if p.status=='AWAITING_APPROVAL': approval_requested(s,oid,ctx[0].id,p.id,'recovery plan')
 return output(p)
def plan_inputs_current(s,p):
 from .integrated_execution import current_hash
 return p.fingerprint==current_hash(s,p)
def approval_current(s,oid,approver_id,creator_id):
 if not approver_id or approver_id==creator_id:return False
 return s.scalar(select(Membership.id).where(Membership.org_id==oid,Membership.user_id==approver_id,Membership.role.in_(APPROVE))) is not None

def sync_agent_plan(s,p):
 for run in s.scalars(select(AgentRun).where(AgentRun.org_id==p.org_id,AgentRun.order_id==p.order_id)):
  if run.result.get('plan_id')==p.id:
   run.result={**run.result,'approval_status':p.status,'execution_phase':'VERIFIED' if p.status=='VERIFIED' else 'READY_TO_EXECUTE' if p.status=='APPROVED' else p.status}
class ResumePolicy(Schema):
 enabled:bool
@app.post(P+'/plans/{plan_id}/resume-policy')
def resume_policy(plan_id:str,data:ResumePolicy,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,PLAN);oid=ctx[1].org_id;org=lock_org(s,oid);p=owned(s,Plan,plan_id,oid)
 if not org.demo or p.creator_id!=ctx[0].id:error(403,'Only the internal proposal creator can configure resumption')
 if p.status!='AWAITING_APPROVAL' or p.expires<=now():error(409,'Configure resumption before approval')
 p.proposal={**p.proposal,'auto_resume':data.enabled}
 audit(s,ctx,'plan.resume_policy_updated',{'id':p.id,'enabled':data.enabled})
 return output(p)
@app.post(P+'/plans/{plan_id}/approve')
def approve(plan_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,APPROVE); oid=ctx[1].org_id; lock_org(s,oid); p=owned(s,Plan,plan_id,oid)
 if p.creator_id==ctx[0].id: error(403,'Separate approver required')
 if p.status!='AWAITING_APPROVAL': error(409,'Plan not awaiting approval')
 if p.expires<=now(): p.status='EXPIRED'
 elif not plan_inputs_current(s,p): p.status='STALE'
 else: p.status='APPROVED'; p.approver_id=ctx[0].id
 audit(s,ctx,'plan.approval_result',{'id':p.id,'status':p.status}); status_changed(s,oid,p.creator_id,ctx[0].id,p.id,'recovery plan',p.status); sync_agent_plan(s,p); return output(p)
@app.post(P+'/plans/{plan_id}/reject')
def reject(plan_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,APPROVE); oid=ctx[1].org_id; lock_org(s,oid); p=owned(s,Plan,plan_id,oid)
 if p.creator_id==ctx[0].id: error(403,'Separate approver required')
 if p.status!='AWAITING_APPROVAL': error(409,'Plan not awaiting approval')
 p.status='REJECTED'; audit(s,ctx,'plan.rejected',{'id':p.id}); status_changed(s,oid,p.creator_id,ctx[0].id,p.id,'recovery plan',p.status); sync_agent_plan(s,p); return output(p)
def verify(s,p):
 purchases=list(s.scalars(select(Purchase).where(Purchase.org_id==p.org_id,Purchase.plan_id==p.id))); reservations=list(s.scalars(select(Reservation).where(Reservation.org_id==p.org_id,Reservation.plan_id==p.id))); shipment=s.scalar(select(Shipment).where(Shipment.org_id==p.org_id,Shipment.plan_id==p.id))
 expected_p=sorted((x['offer_id'],x['quantity'],x['cost_paise']) for x in p.proposal['purchases']); actual_p=sorted((x.offer_id,x.quantity,x.cost_paise) for x in purchases); expected_r=sorted((x['stock_id'],x['quantity']) for x in p.proposal['allocations']); actual_r=sorted((x.stock_id,x.quantity) for x in reservations)
 schedule_ok,schedule_id=True,None
 if p.proposal.get('planning_mode')=='integrated':
  from .integrated_execution import verify_schedule
  schedule_ok,schedule_id=verify_schedule(s,p,shipment)
 return {'schedule_id':schedule_id,'verified':schedule_ok and expected_p==actual_p and expected_r==actual_r and shipment is not None and shipment.quantity==p.proposal['demand'] and shipment.order_id==p.order_id,'purchase_ids':[x.id for x in purchases],'reservation_ids':[x.id for x in reservations],'shipment_id':shipment.id if shipment else None,'external_commitments':False}
@app.post(P+'/plans/{plan_id}/execute')
def execute(plan_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 guard(ctx,PLAN); oid=ctx[1].org_id; o=lock_org(s,oid); p=owned(s,Plan,plan_id,oid)
 if not o.demo: error(403,'Demonstration organizations only')
 if p.status=='VERIFIED': return {'plan':output(p),'verification':verify(s,p),'replayed':True}
 if p.status!='APPROVED': error(409,'Approved plan required')
 if p.expires<=now() or not approval_current(s,oid,p.approver_id,p.creator_id) or not plan_inputs_current(s,p):
  p.status='EXPIRED' if p.expires<=now() else 'STALE'; audit(s,ctx,'plan.invalidated',{'id':p.id,'status':p.status}); sync_agent_plan(s,p); return {'plan':output(p),'verification':None}
 result=p.proposal
 integrated=result.get('planning_mode')=='integrated'
 if integrated:
  from .integrated_execution import inputs,validate
  validate(result,inputs(s,oid,p.order_id,result['carrier_id']),result['minimum_order_units'])
 for a in result['allocations']:
  stock=owned(s,Stock,a['stock_id'],oid); stock.reserved+=a['quantity']; s.add(Reservation(org_id=oid,plan_id=p.id,stock_id=stock.id,quantity=a['quantity']))
 for a in result['purchases']:
  offer=owned(s,Offer,a['offer_id'],oid); offer.capacity-=a['quantity']; s.add(Purchase(org_id=oid,plan_id=p.id,offer_id=offer.id,quantity=a['quantity'],cost_paise=a['cost_paise']))
 o.committed_paise+=result['total_cost_paise'] if integrated else result['procurement_cost_paise']; order=owned(s,Order,p.order_id,oid); order.status='RECOVERY_PLANNED'; shipment=Shipment(org_id=oid,plan_id=p.id,order_id=order.id,quantity=order.quantity);s.add(shipment);s.flush()
 if integrated:
  from .integrated_execution import schedule
  schedule(s,p,shipment)
 for d in rows(s,Disruption,oid):
  if d.order_id==order.id and d.status=='OPEN': d.status='RECOVERY_PLANNED'
 s.flush(); evidence=verify(s,p)
 if not evidence['verified']: error(500,'Execution verification failed; rolled back')
 p.status='VERIFIED'; audit(s,ctx,'plan.verified',{'id':p.id,**evidence}); status_changed(s,oid,p.creator_id,ctx[0].id,p.id,'recovery plan',p.status); sync_agent_plan(s,p); return {'plan':output(p),'verification':evidence,'replayed':False}
@app.get(P+'/plans/{plan_id}/verify')
def verification(plan_id:str,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 p=owned(s,Plan,plan_id,ctx[1].org_id); return verify(s,p)

# Explicit, bounded read-only tool console. Group labels are not autonomous agents.
from .tools import REGISTRY, OrderArgs, metadata, run_read_tool, FILTER_MODELS, filtered_snapshot
from pydantic import ValidationError
class ToolInput(Schema):
 name:str=Field(min_length=1,max_length=80)
 arguments:dict|OrderArgs
@app.get(P+'/tools')
def tool_registry(ctx=Depends(org_context,scope="function")):
 return metadata()
@app.post(P+'/tools/execute')
def tool_execute(data:ToolInput,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
 if data.name not in REGISTRY: error(404,'Tool not registered')
 try: arguments=FILTER_MODELS.get(data.name,OrderArgs).model_validate(data.arguments.model_dump() if isinstance(data.arguments,OrderArgs) else data.arguments)
 except ValidationError: error(422,'Invalid arguments for selected tool')
 oid=ctx[1].org_id; lock_org(s,oid); agent,desc,fn=REGISTRY[data.name]; start=time.monotonic(); snap=tool_snapshot(s,oid,arguments.order_id)
 if data.name in FILTER_MODELS:
  if getattr(arguments,'warehouse_id',None):owned(s,Warehouse,arguments.warehouse_id,oid)
  if getattr(arguments,'supplier_id',None):owned(s,Supplier,arguments.supplier_id,oid)
  snap=filtered_snapshot(data.name,snap,arguments)
 result=run_read_tool(data.name,snap); trace=uid()
 evidence={'trace_id':trace,'tool':data.name,'agent_group':agent,'order_id':arguments.order_id,'arguments':arguments.model_dump(exclude_none=True),'snapshot_fingerprint':fingerprint(snap),'duration_ms':round((time.monotonic()-start)*1000,3),'result':result,'mode':'explicit read-only tool selection'}
 audit(s,ctx,'tool.executed',evidence); return evidence

from . import operations

def tool_snapshot(s,oid,order_id):
 snap=snapshot(s,oid,order_id)
 product_id=snap['order']['product_id']
 supplier_ids={o['supplier_id'] for o in snap['offers']}
 offer_ids=[o['id'] for o in snap['offers']]
 snap['sales_history']=[{'period':period,'units':units} for period,units in reversed(s.execute(select(SalesObservation.period,func.sum(SalesObservation.units)).where(SalesObservation.org_id==oid,SalesObservation.product_id==product_id).group_by(SalesObservation.period).order_by(SalesObservation.period.desc()).limit(5000)).all())]
 snap['shipments']=[output(x) for x in s.scalars(select(Shipment).where(Shipment.org_id==oid,Shipment.order_id==order_id).order_by(Shipment.id))]
 snap['transport_providers']=[output(x) for x in rows(s,TransportProvider,oid)]
 snap['related_orders']=[output(x) for x in s.scalars(select(Order).where(Order.org_id==oid,Order.product_id==product_id).order_by(Order.id))]
 snap['disruptions']=[output(x) for x in s.scalars(select(Disruption).where(Disruption.org_id==oid,Disruption.order_id==order_id).order_by(Disruption.id))]
 snap['simulations']=[output(x) for x in reversed(list(s.scalars(select(SimulationRecord).where(SimulationRecord.org_id==oid,SimulationRecord.order_id==order_id).order_by(SimulationRecord.created_at.desc(),SimulationRecord.id.desc()).limit(20))))]
 snap['demo']=s.get(Organization,oid).demo
 rule=s.scalar(select(BusinessRule).where(BusinessRule.org_id==oid,BusinessRule.product_id==product_id))
 snap['business_rule']=output(rule) if rule else None
 snap['supplier_performance']=[output(x) for x in s.scalars(select(SupplierPerformance).where(SupplierPerformance.org_id==oid,SupplierPerformance.supplier_id.in_(supplier_ids)).order_by(SupplierPerformance.id))] if supplier_ids else []
 snap['route_matrices']=[output(x) for x in reversed(list(s.scalars(select(RouteMatrix).where(RouteMatrix.org_id==oid).order_by(RouteMatrix.created_at.desc(),RouteMatrix.id.desc()).limit(10))))]
 snap['supplier_purchase_history']=[output(p) for p in s.scalars(select(Purchase).where(Purchase.org_id==oid,Purchase.offer_id.in_(offer_ids)).order_by(Purchase.id)).all()] if offer_ids else []
 return snap
from . import intelligence

from . import knowledge

from . import notifications
from . import lifecycle
from . import logistics
from . import action_gateway

from . import workflow_jobs,extended_seed

from . import account_recovery,google_oauth,localization

from . import management

from . import analytics

from . import memory

from . import mcp_credentials

from . import monitoring,incidents,portfolio,offer_policies


# Tenant-scoped deterministic intelligence services.
# Results are persisted in the existing audit/domain-event ledger; calculations
# never mutate stock, purchase orders, supplier records or external systems.
from .demand_forecasting import forecast_demand, rolling_backtest
from .inventory_intelligence import (
    safety_stock as calculate_safety_stock,
    reorder_point as calculate_reorder_point,
    economic_order_quantity as calculate_eoq,
    days_of_inventory as calculate_days_inventory,
    stockout_risk as calculate_stockout_risk,
    abc_xyz_classification,
)
from .spreadsheet_intelligence import read_csv as intelligence_read_csv, read_xlsx as intelligence_read_xlsx, read_xlsx_all as intelligence_read_xlsx_all, build_xlsx as intelligence_build_xlsx, build_xlsx_with_formulas as intelligence_build_xlsx_with_formulas, join_records as intelligence_join_records, pivot_records as intelligence_pivot_records, profile_table, suggest_supply_chain_columns, clean_records
from .supplier_intelligence import supplier_scorecard
from .provider_integrations import integration_status

class SpreadsheetFormulaExportRequest(Schema):
    records:list[dict]=Field(min_length=1,max_length=50000)
    formulas:dict[str,str]=Field(min_length=1,max_length=500)
    sheet_name:str=Field(default='SupplyMind',min_length=1,max_length=31)

class InvoiceLineItem(Schema):
    sku:str=Field(min_length=1,max_length=60)
    quantity:int=Field(gt=0,le=10000000)
    unit_price_paise:int=Field(ge=0,le=10**12)

class InvoiceReconciliationRequest(Schema):
    purchase_id:str=Field(min_length=1,max_length=36)
    invoice_total_paise:int=Field(ge=0,le=10**14)
    tolerance_paise:int=Field(default=100,ge=0,le=1000000)
    invoice_number:str|None=Field(default=None,max_length=80)
    invoice_lines:list[InvoiceLineItem]=Field(default_factory=list,max_length=500)

class SpreadsheetExportRequest(Schema):
    records:list[dict]=Field(min_length=1,max_length=50000)
    sheet_name:str=Field(default='SupplyMind',min_length=1,max_length=31)

class CommunicationConsentRequest(Schema):
    channel:str=Field(pattern="^(sms|whatsapp)$")
    recipient:str=Field(min_length=9,max_length=20)
    opted_in:bool
    consent_confirmed:bool=False
    consent_source:str=Field(min_length=1,max_length=80)

class OperationalEmailRequest(Schema):
    recipient:str=Field(min_length=5,max_length=254)
    subject:str=Field(min_length=1,max_length=200)
    body:str=Field(min_length=1,max_length=10000)
    idempotency_key:str=Field(min_length=8,max_length=100)
    confirm_send:bool=False

class OperationalMessageRequest(Schema):
    channel:str=Field(pattern="^(sms|whatsapp)$")
    recipient:str=Field(min_length=9,max_length=32)
    body:str=Field(min_length=1,max_length=1500)
    idempotency_key:str=Field(min_length=8,max_length=100)
    confirm_send:bool=False

class ForecastRequest(Schema):
    sku:str=Field(min_length=1,max_length=60)
    demand:list[float]=Field(min_length=3,max_length=5000)
    horizon:int=Field(default=7,ge=1,le=90)
    window:int=Field(default=7,ge=1,le=5000)
    season_length:int|None=Field(default=None,ge=1,le=5000)
    run_backtest:bool=True

class SalesObservationRow(Schema):
    sku:str=Field(min_length=1,max_length=60)
    warehouse_id:str=Field(min_length=1,max_length=36)
    period:int=Field(ge=20000101,le=21001231)
    units:int=Field(ge=0,le=10**7)

class SalesImportRequest(Schema):
    rows:list[SalesObservationRow]=Field(min_length=1,max_length=5000)
    source:str=Field(default="manual",min_length=1,max_length=40)

class InventoryPolicyRequest(Schema):
    on_hand_units:float=Field(ge=0,le=10**9)
    average_daily_demand:float=Field(ge=0,le=10**7)
    daily_demand_stddev:float=Field(default=0,ge=0,le=10**7)
    lead_time_days:float=Field(ge=0,le=3650)
    service_factor:float=Field(default=1.65,ge=0,le=10)
    annual_demand:float=Field(default=0,ge=0,le=10**10)
    order_cost:float=Field(default=0,ge=0,le=10**10)
    annual_holding_cost_per_unit:float=Field(default=0,ge=0,le=10**10)

class SpreadsheetProfileRequest(Schema):
    records:list[dict]=Field(min_length=1,max_length=50000)

class SupplierScorecardRequest(Schema):
    deliveries:list[dict]=Field(min_length=1,max_length=10000)
    quality_events:list[dict]=Field(default_factory=list,max_length=10000)

class SegmentationRequest(Schema):
    items:list[dict]=Field(min_length=1,max_length=10000)

@app.get(P+'/intelligence/providers')
def intelligence_providers(ctx=Depends(org_context,scope="function")):
    # Configuration readiness only; this is not a live provider health check.
    return {'providers':integration_status(),'health_checked':False}

@app.post(P+'/intelligence/sales-observations')
def intelligence_sales_import(data:SalesImportRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','warehouse'})
    oid=ctx[1].org_id
    from datetime import datetime
    keys=set()
    saved=0
    for row in data.rows:
        try: datetime.strptime(str(row.period),"%Y%m%d")
        except ValueError: error(422,"Sales period must be a valid YYYYMMDD calendar date")
        key=(row.sku,row.warehouse_id,row.period)
        if key in keys:error(422,"Duplicate SKU, warehouse and period in the same import")
        keys.add(key)
        product=s.scalar(select(Product).where(Product.org_id==oid,Product.sku==row.sku))
        warehouse=s.scalar(select(Warehouse).where(Warehouse.org_id==oid,Warehouse.id==row.warehouse_id))
        if not product or not warehouse:error(422,"Every SKU and warehouse must belong to this organization")
        existing=s.scalar(select(SalesObservation).where(SalesObservation.org_id==oid,SalesObservation.product_id==product.id,SalesObservation.warehouse_id==warehouse.id,SalesObservation.period==row.period))
        if existing:
            existing.units=row.units
            existing.source=data.source
        else:
            s.add(SalesObservation(org_id=oid,product_id=product.id,warehouse_id=warehouse.id,period=row.period,units=row.units,source=data.source))
        saved+=1
    audit(s,ctx,'intelligence.sales_imported',{'rows':saved,'source':data.source})
    return {'saved_rows':saved,'source':data.source,'period_format':'YYYYMMDD','note':'Import zero-demand days explicitly to preserve daily forecast intervals.'}

@app.get(P+'/intelligence/forecast-from-records/{sku}')
def intelligence_forecast_from_records(sku:str,horizon:int=7,warehouse_id:str|None=None,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    if not 1<=horizon<=90:error(422,"Horizon must be between 1 and 90 days")
    oid=ctx[1].org_id
    product=s.scalar(select(Product).where(Product.org_id==oid,Product.sku==sku))
    if not product:error(404,"SKU not found")
    query=select(SalesObservation).where(SalesObservation.org_id==oid,SalesObservation.product_id==product.id)
    if warehouse_id:
        if not s.scalar(select(Warehouse.id).where(Warehouse.org_id==oid,Warehouse.id==warehouse_id)):error(404,"Warehouse not found")
        query=query.where(SalesObservation.warehouse_id==warehouse_id)
    observations=s.execute(select(SalesObservation.period,func.sum(SalesObservation.units)).where(SalesObservation.org_id==oid,SalesObservation.product_id==product.id,*( [SalesObservation.warehouse_id==warehouse_id] if warehouse_id else [])).group_by(SalesObservation.period).order_by(SalesObservation.period.desc()).limit(5000)).all()
    history=[units for period,units in reversed(observations)]
    if len(history)<3:error(422,"At least three persisted daily observations are required")
    try:
        result=forecast_demand(history,horizon=horizon,window=min(7,len(history)))
        backtest=rolling_backtest(history,minimum_train_size=min(3,len(history)-1),window=min(7,len(history))) if len(history)>=4 else None
    except ValueError as exc:error(422,str(exc))
    payload={'sku':sku,'warehouse_id':warehouse_id,'observation_count':len(history),'forecast':result,'backtest':backtest,'source':'persisted tenant sales observations'}
    audit(s,ctx,'intelligence.persisted_forecast',{'sku':sku,'warehouse_id':warehouse_id,'observations':len(history),'horizon':horizon,'method':result['selected']['method']})
    trace_operation('persisted-demand-forecast',oid,'forecast',{'sku':sku,'observations':len(history),'horizon':horizon},{'forecast_points':len(result['selected']['forecast'])})
    return payload

@app.get(P+'/intelligence/inventory-from-records/{sku}')
def intelligence_inventory_from_records(sku:str,warehouse_id:str|None=None,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id
    product=s.scalar(select(Product).where(Product.org_id==oid,Product.sku==sku))
    if not product:error(404,"SKU not found")
    stock_query=select(Stock).where(Stock.org_id==oid,Stock.product_id==product.id)
    if warehouse_id:stock_query=stock_query.where(Stock.warehouse_id==warehouse_id)
    stocks=s.scalars(stock_query).all()
    if warehouse_id and not s.scalar(select(Warehouse.id).where(Warehouse.org_id==oid,Warehouse.id==warehouse_id)):error(404,"Warehouse not found")
    on_hand=sum(x.quantity-x.reserved for x in stocks)
    observations=s.execute(select(SalesObservation.period,func.sum(SalesObservation.units)).where(SalesObservation.org_id==oid,SalesObservation.product_id==product.id,*( [SalesObservation.warehouse_id==warehouse_id] if warehouse_id else [])).group_by(SalesObservation.period).order_by(SalesObservation.period.desc()).limit(90)).all()
    if len(observations)<1:error(422,"At least one persisted daily sales observation is required")
    values=[units for period,units in observations];average=sum(values)/len(values);variance=sum((x-average)**2 for x in values)/len(values)
    offer_query=select(Offer).where(Offer.org_id==oid,Offer.product_id==product.id,Offer.supplier_id.in_(select(Supplier.id).where(Supplier.org_id==oid,Supplier.active==True)))
    offers=s.scalars(offer_query).all();lead=max((x.lead_days for x in offers),default=0)
    safety=calculate_safety_stock(variance**0.5,lead,1.65)
    reorder=calculate_reorder_point(average,lead,safety['safety_stock_units'])
    result={'sku':sku,'warehouse_id':warehouse_id,'on_hand_units':on_hand,'average_daily_demand':round(average,4),'daily_demand_stddev':round(variance**0.5,4),'lead_time_days':lead,'safety_stock':safety,'reorder_policy':reorder,'inventory_cover':calculate_days_inventory(on_hand,average),'stockout_risk':calculate_stockout_risk(on_hand,average,lead),'source':'persisted tenant sales, inventory and supplier offers'}
    audit(s,ctx,'intelligence.persisted_inventory_policy',{'sku':sku,'warehouse_id':warehouse_id,'on_hand_units':on_hand,'reorder_point':reorder['reorder_point_units']})
    trace_operation('persisted-inventory-policy',oid,'inventory_policy',{'sku':sku,'on_hand_units':on_hand,'lead_time_days':lead},{'risk_level':result['stockout_risk']['risk_level']})
    return result

@app.post(P+'/intelligence/forecast')
def intelligence_forecast(data:ForecastRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id
    try:
        result=forecast_demand(data.demand,data.horizon,data.window,data.season_length)
        backtest=rolling_backtest(data.demand,minimum_train_size=min(3,max(2,len(data.demand)-1)),window=min(data.window,len(data.demand))) if data.run_backtest and len(data.demand)>=4 else None
    except ValueError as exc:
        error(422,str(exc))
    payload={'sku':data.sku,'forecast':result,'backtest':backtest,'input_observations':len(data.demand),'method':'deterministic_baseline'}
    audit(s,ctx,'intelligence.forecast',payload)
    trace_operation('demand-forecast',oid,'forecast',{'sku':data.sku,'observations':len(data.demand),'horizon':data.horizon},{'method':result['selected']['method'],'forecast_points':len(result['selected']['forecast'])})
    return payload

@app.post(P+'/intelligence/inventory-policy')
def intelligence_inventory_policy(data:InventoryPolicyRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id
    try:
        safety=calculate_safety_stock(data.daily_demand_stddev,data.lead_time_days,data.service_factor)
        reorder=calculate_reorder_point(data.average_daily_demand,data.lead_time_days,safety['safety_stock_units'])
        cover=calculate_days_inventory(data.on_hand_units,data.average_daily_demand)
        risk_result=calculate_stockout_risk(data.on_hand_units,data.average_daily_demand,data.lead_time_days)
        eoq=None
        if data.annual_demand>0 and data.order_cost>0 and data.annual_holding_cost_per_unit>0:
            eoq=calculate_eoq(data.annual_demand,data.order_cost,data.annual_holding_cost_per_unit)
    except ValueError as exc:
        error(422,str(exc))
    result={'safety_stock':safety,'reorder_policy':reorder,'inventory_cover':cover,'stockout_risk':risk_result,'economic_order_quantity':eoq}
    audit(s,ctx,'intelligence.inventory_policy',result)
    trace_operation('inventory-policy',oid,'inventory_policy',{'lead_time_days':data.lead_time_days,'on_hand_units':data.on_hand_units},{'risk_level':risk_result['risk_level'],'reorder_point_units':reorder['reorder_point_units']})
    return result

@app.post(P+'/intelligence/spreadsheet/profile')
def intelligence_spreadsheet_profile(data:SpreadsheetProfileRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    oid=ctx[1].org_id
    try:
        profile=profile_table(data.records)
        result={'profile':profile,'suggested_columns':suggest_supply_chain_columns(data.records),'cleaning_preview':clean_records(data.records)}
    except ValueError as exc:
        error(422,str(exc))
    audit(s,ctx,'intelligence.spreadsheet_profile',{'rows':profile['row_count'],'columns':profile['column_count'],'duplicates':profile['duplicate_rows']})
    trace_operation('spreadsheet-profile',oid,'spreadsheet_profile',{'rows':profile['row_count'],'columns':profile['column_count']},{'duplicates':profile['duplicate_rows']})
    return result

@app.post(P+'/intelligence/spreadsheet/csv')
async def intelligence_spreadsheet_csv(request:Request,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    content=await request.body()
    try:
        records=intelligence_read_csv(content)
        result={'profile':profile_table(records),'suggested_columns':suggest_supply_chain_columns(records),'cleaning_preview':clean_records(records)}
    except ValueError as exc:
        error(422,str(exc))
    audit(s,ctx,'intelligence.spreadsheet_csv_profile',{'rows':len(records),'columns':len(records[0]) if records else 0})
    trace_operation('spreadsheet-csv-profile',ctx[1].org_id,'spreadsheet_profile',{'rows':len(records),'columns':len(records[0]) if records else 0},{'status':'success'})
    return result


@app.post(P+'/intelligence/spreadsheet/xlsx')
async def intelligence_spreadsheet_xlsx(request:Request,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    content=await request.body()
    try:
        records=intelligence_read_xlsx(content)
        result={'profile':profile_table(records),'suggested_columns':suggest_supply_chain_columns(records),'cleaning_preview':clean_records(records)}
    except ValueError as exc:
        error(422,str(exc))
    audit(s,ctx,'intelligence.spreadsheet_xlsx_profile',{'rows':len(records),'columns':len(records[0]) if records else 0})
    trace_operation('spreadsheet-xlsx-profile',ctx[1].org_id,'spreadsheet_profile',{'rows':len(records),'columns':len(records[0]) if records else 0},{'status':'success'})
    return result


@app.post(P+'/intelligence/spreadsheet/workbook')
async def intelligence_spreadsheet_workbook(request:Request,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    content=await request.body()
    try:
        sheets=await asyncio.to_thread(intelligence_read_xlsx_all,content)
        result=await asyncio.to_thread(lambda:{'sheet_count':len(sheets),'sheets':{name:{'profile':profile_table(records),'suggested_columns':suggest_supply_chain_columns(records),'cleaning_preview':clean_records(records)} for name,records in sheets.items()}})
    except ValueError as exc:
        error(422,str(exc))
    audit(s,ctx,'intelligence.spreadsheet_workbook_profiled',{'sheet_count':len(sheets),'sheet_names':list(sheets)[:20]})
    trace_operation('spreadsheet-workbook-profile',ctx[1].org_id,'spreadsheet_workbook',{'sheet_count':len(sheets)},{'status':'success'})
    return result


@app.post(P+'/intelligence/spreadsheet/export-formulas.xlsx')
def intelligence_spreadsheet_export_formulas(data:SpreadsheetFormulaExportRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','procurement','finance','warehouse','auditor'})
    try:content=intelligence_build_xlsx_with_formulas(data.records,data.formulas,data.sheet_name)
    except ValueError as exc:error(422,str(exc))
    audit(s,ctx,'intelligence.spreadsheet_formula_exported',{'rows':len(data.records),'formula_count':len(data.formulas)})
    return Response(content=content,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename="supplymind-formula-export.xlsx"','Cache-Control':'no-store'})


@app.post(P+'/intelligence/spreadsheet/workbook/join')
async def intelligence_spreadsheet_join(request:Request,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','procurement','finance','warehouse','auditor'})
    content=await request.body()
    try:
        sheets=await asyncio.to_thread(intelligence_read_xlsx_all,content)
        left_name=request.headers.get('x-left-sheet','')
        right_name=request.headers.get('x-right-sheet','')
        if left_name not in sheets or right_name not in sheets:error(422,'Select existing worksheet names')
        result=await asyncio.to_thread(intelligence_join_records,sheets[left_name],sheets[right_name],request.headers.get('x-left-key',''),request.headers.get('x-right-key',''),request.headers.get('x-join-type','left'))
    except ValueError as exc:error(422,str(exc))
    audit(s,ctx,'intelligence.spreadsheet_joined',{'left_sheet':left_name,'right_sheet':right_name,'result_rows':result['result_rows']})
    return result


@app.post(P+'/intelligence/spreadsheet/workbook/pivot')
async def intelligence_spreadsheet_pivot(request:Request,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','procurement','finance','warehouse','auditor'})
    content=await request.body()
    try:
        sheets=await asyncio.to_thread(intelligence_read_xlsx_all,content)
        sheet_name=request.headers.get('x-sheet-name','')
        if sheet_name not in sheets:error(422,'Select an existing worksheet name')
        result=await asyncio.to_thread(intelligence_pivot_records,sheets[sheet_name],request.headers.get('x-group-by',''),request.headers.get('x-sum-column') or None)
    except ValueError as exc:error(422,str(exc))
    audit(s,ctx,'intelligence.spreadsheet_pivoted',{'sheet_name':sheet_name,'groups':result['groups']})
    return result


@app.post(P+'/intelligence/spreadsheet/export.xlsx')
def intelligence_spreadsheet_export(data:SpreadsheetExportRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','procurement','finance','warehouse','auditor'})
    try:
        content=intelligence_build_xlsx(data.records,data.sheet_name)
    except ValueError as exc:
        error(422,str(exc))
    audit(s,ctx,'intelligence.spreadsheet_xlsx_exported',{'rows':len(data.records),'columns':len(data.records[0])})
    return Response(content=content,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename="supplymind-export.xlsx"','Cache-Control':'no-store'})


@app.post(P+'/intelligence/supplier-scorecard')
def intelligence_supplier_scorecard(data:SupplierScorecardRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    try:
        result=supplier_scorecard(data.deliveries,data.quality_events)
    except (ValueError,KeyError,TypeError) as exc:
        error(422,'Invalid supplier observation data')
    audit(s,ctx,'intelligence.supplier_scorecard',{'delivery_observations':result['delivery_observations'],'quality_inspected_units':result['quality_inspected_units']})
    trace_operation('supplier-scorecard',ctx[1].org_id,'supplier_scorecard',{'delivery_observations':result['delivery_observations']},{'on_time_rate':result['on_time_delivery_rate'],'defect_rate':result['defect_rate']})
    return result

@app.post(P+'/intelligence/abc-xyz')
def intelligence_abc_xyz(data:SegmentationRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    try:
        result=abc_xyz_classification(data.items)
    except (ValueError,KeyError,TypeError) as exc:
        error(422,'Invalid ABC/XYZ item data')
    audit(s,ctx,'intelligence.abc_xyz',{'item_count':len(result)})
    trace_operation('abc-xyz-classification',ctx[1].org_id,'abc_xyz',{'item_count':len(result)},{'classified_items':len(result)})
    return {'classifications':result,'method':'ABC annual consumption value; XYZ population coefficient of variation'}

@app.get(P+'/intelligence/history')
def intelligence_history(limit:int=20,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    limit=max(1,min(limit,100))
    entries=list(s.scalars(select(Audit).where(Audit.org_id==ctx[1].org_id,Audit.action.like('intelligence.%')).order_by(Audit.at.desc(),Audit.id.desc()).limit(limit)))
    return {'runs':[{'id':x.id,'action':x.action,'detail':{k:v for k,v in x.detail.items() if k not in {'callback_token_hash','stream_token_hash','stream_expires_at'}},'created_at':x.at,'actor_id':x.actor_id} for x in entries]}


# Optional multilingual and voice provider actions. Every outbound call requires
# explicit per-request confirmation, role authorization and recorded consent.
from .provider_integrations import sarvam_translate, sarvam_text_to_speech, exotel_outbound_call
from .observability import trace_operation

class TranslationRequest(Schema):
    text:str=Field(min_length=1,max_length=10000)
    source_language:str=Field(min_length=2,max_length=12)
    target_language:str=Field(min_length=2,max_length=12)
    allow_external_processing:bool=False

class SpeechRequest(Schema):
    text:str=Field(min_length=1,max_length=2500)
    language_code:str=Field(min_length=2,max_length=12)
    speaker:str=Field(min_length=1,max_length=80)
    allow_external_processing:bool=False

class ExotelVoiceCallRequest(Schema):
    to_number:str=Field(min_length=9,max_length=16)
    recipient_consented:bool=False
    allow_external_processing:bool=False
    allow_hosted_ai_processing:bool=False
    confirm_call:bool=False

class ExotelCallRequest(Schema):
    from_number:str=Field(min_length=9,max_length=16)
    to_number:str=Field(min_length=9,max_length=16)
    recipient_consented:bool=False
    confirm_call:bool=False

@app.post(P+'/intelligence/translate')
def intelligence_translate(data:TranslationRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    if not data.allow_external_processing:
        error(400,'Explicit external-processing consent is required')
    guard(ctx,{'admin','manager'})
    try:
        result=sarvam_translate(data.text,data.source_language,data.target_language,approved=True)
    except (RuntimeError,ValueError) as exc:
        error(503 if isinstance(exc,RuntimeError) else 422,str(exc))
    audit(s,ctx,'intelligence.translation_requested',{'source_language':data.source_language,'target_language':data.target_language,'characters':len(data.text)})
    trace_operation('sarvam-translation',ctx[1].org_id,'translation',{'source_language':data.source_language,'target_language':data.target_language,'characters':len(data.text)},{'status':'success'})
    return result

@app.post(P+'/intelligence/speech')
def intelligence_speech(data:SpeechRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    if not data.allow_external_processing:
        error(400,'Explicit external-processing consent is required')
    guard(ctx,{'admin','manager'})
    try:
        result=sarvam_text_to_speech(data.text,data.language_code,data.speaker,approved=True)
    except (RuntimeError,ValueError) as exc:
        error(503 if isinstance(exc,RuntimeError) else 422,str(exc))
    audit(s,ctx,'intelligence.speech_generated',{'language_code':data.language_code,'speaker':data.speaker,'characters':len(data.text)})
    trace_operation('sarvam-text-to-speech',ctx[1].org_id,'speech',{'language_code':data.language_code,'characters':len(data.text)},{'status':'success'})
    return result

@app.post(P+'/intelligence/exotel/call')
def intelligence_exotel_call(data:ExotelCallRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin'})
    if not data.confirm_call or not data.recipient_consented or not data.allow_external_processing:
        error(400,'Explicit call confirmation, recipient consent and audio-processing consent are required')
    base=os.getenv('PUBLIC_BASE_URL','').rstrip('/')
    if not base.startswith('https://'):error(503,'A public HTTPS base URL is required for Exotel callbacks')
    callback_token=secrets.token_urlsafe(32)
    callback_url=base+'/api/v1/integrations/exotel/status?token='+callback_token
    try:
        result=exotel_outbound_call(data.from_number,data.to_number,approved=True,status_callback=callback_url)
    except (RuntimeError,ValueError) as exc:
        error(503 if isinstance(exc,RuntimeError) else 422,str(exc))
    response=result.get('response',{}) if isinstance(result,dict) else {}
    call_sid=response.get('Call',{}).get('Sid') or response.get('Sid')
    if not call_sid:error(502,'Exotel accepted the request without returning a call reference')
    token_hash=hashlib.sha256(callback_token.encode()).hexdigest()
    audit(s,ctx,'intelligence.exotel_call_started',{'call_sid':str(call_sid)[:120],'recipient':'[redacted]','status_code':result.get('status_code'),'callback_token_hash':token_hash})
    return {'status':'submitted','call_sid':call_sid,'status_code':result.get('status_code'),'status_callback_configured':True,'recording_enabled':False}


@app.post(P+'/intelligence/exotel/voice-agent')
def intelligence_exotel_voice_agent(data:ExotelVoiceCallRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin'})
    if not data.confirm_call or not data.recipient_consented:
        error(400,'Explicit call confirmation and recipient consent are required')
    if os.getenv('ENABLE_SARVAM','false').lower()!='true' or not os.getenv('SARVAM_API_KEY') or not os.getenv('SARVAM_VOICE_SPEAKER'):
        error(503,'Enable Sarvam and configure SARVAM_VOICE_SPEAKER before starting the voice agent')
    from .local_model import enabled as model_enabled, chat_model, hosted_enabled, ai_provider
    if not model_enabled() or not chat_model():
        error(503,'Enable and configure a local or hosted language model before starting the voice agent')
    if hosted_enabled() and ai_provider()=='gemini' and not os.getenv('GEMINI_API_KEY'):
        error(503,'GEMINI_API_KEY is required for hosted Gemini voice responses')
    if hosted_enabled() and ai_provider()!='gemini' and not os.getenv('HOSTED_LLM_API_KEY'):
        error(503,'HOSTED_LLM_API_KEY is required for hosted voice responses')
    if hosted_enabled() and (os.getenv('ALLOW_HOSTED_AI_DATA','false').lower()!='true' or not data.allow_hosted_ai_processing):
        error(400,'Hosted-model transcript processing requires explicit consent and ALLOW_HOSTED_AI_DATA=true')
    base=os.getenv('PUBLIC_BASE_URL','').rstrip('/')
    if not base.startswith('https://'):error(503,'A public HTTPS base URL is required for Exotel voice agent')
    stream_token=secrets.token_urlsafe(32)
    callback_token=secrets.token_urlsafe(32)
    stream_url=base.replace('https://','wss://',1)+'/api/v1/integrations/exotel/voice-stream?token='+stream_token
    callback_url=base+'/api/v1/integrations/exotel/status?token='+callback_token
    detail={'call_sid':None,'recipient':'[redacted]','stream_token_hash':hashlib.sha256(stream_token.encode()).hexdigest(),'stream_expires_at':time.time()+900,'callback_token_hash':hashlib.sha256(callback_token.encode()).hexdigest(),'voice_agent':True,'recipient_call_consent':True,'sarvam_audio_processing_consent':True,'hosted_llm_transcript_consent':bool(data.allow_hosted_ai_processing)}
    call_audit=Audit(org_id=ctx[1].org_id,actor_id=ctx[0].id,action='intelligence.exotel_call_started',detail=detail,at=now())
    s.add(call_audit);s.flush()
    from .provider_integrations import exotel_voice_agent_call
    try:
        result=exotel_voice_agent_call(data.to_number,stream_url,status_callback=callback_url,approved=True)
    except (RuntimeError,ValueError) as exc:
        s.delete(call_audit)
        error(503 if isinstance(exc,RuntimeError) else 422,str(exc))
    response=result.get('response',{}) if isinstance(result,dict) else {}
    call_sid=response.get('Call',{}).get('Sid') or response.get('Sid')
    if not call_sid:
        s.delete(call_audit);error(502,'Exotel did not return a call reference')
    call_audit.detail={**detail,'call_sid':str(call_sid)[:120],'status_code':result.get('status_code')}
    audit(s,ctx,'intelligence.exotel_voice_agent_started',{'call_sid':str(call_sid)[:120],'recipient':'[redacted]','language_mode':os.getenv('SARVAM_VOICE_LANGUAGE','auto')})
    return {'status':'submitted','call_sid':call_sid,'voice_agent':'Sarvam Saaras v4 + Bulbul v4 Flash','recording_enabled':False,'status_callback_configured':True}


@app.websocket('/api/v1/integrations/exotel/voice-stream')
async def exotel_voice_stream(websocket:WebSocket,s=Depends(db,scope="function")):
    token=websocket.query_params.get('token','')
    if len(token)<32:
        await websocket.close(code=1008,reason='Invalid stream token');return
    token_hash=hashlib.sha256(token.encode()).hexdigest()
    candidates=s.scalars(select(Audit).where(Audit.action=='intelligence.exotel_call_started').order_by(Audit.at.desc()).limit(500)).all()
    matched=next((x for x in candidates if secrets.compare_digest(str(x.detail.get('stream_token_hash','')),token_hash)),None)
    if not matched or float(matched.detail.get('stream_expires_at',0))<time.time():
        await websocket.close(code=1008,reason='Unknown or expired voice session');return
    from .voice_agent import run_exotel_voice_agent
    stock_units=s.scalar(select(func.coalesce(func.sum(Stock.quantity-Stock.reserved),0)).where(Stock.org_id==matched.org_id)) or 0
    product_count=s.scalar(select(func.count(Product.id)).where(Product.org_id==matched.org_id)) or 0
    open_orders=s.scalar(select(func.count(Order.id)).where(Order.org_id==matched.org_id,Order.status=='OPEN')) or 0
    active_shipments=s.scalar(select(func.count(Shipment.id)).where(Shipment.org_id==matched.org_id,Shipment.status.in_(['PLANNED','IN_TRANSIT','DELAYED']))) or 0
    open_disruptions=s.scalar(select(func.count(Disruption.id)).where(Disruption.org_id==matched.org_id,Disruption.status=='OPEN')) or 0
    context={'products':product_count,'available_stock_units':int(stock_units),'open_orders':open_orders,'active_shipments':active_shipments,'open_disruptions':open_disruptions}
    # Release the database connection before the long-lived voice stream.
    s.close()
    await run_exotel_voice_agent(websocket,matched.org_id,context)


@app.post('/api/v1/integrations/resend/webhook')
async def resend_webhook(request:Request,s=Depends(db,scope="function")):
    from .provider_integrations import verify_resend_webhook
    raw=await request.body()
    secret=os.getenv('RESEND_WEBHOOK_SECRET','')
    headers={k.lower():v for k,v in request.headers.items()}
    if not secret or not verify_resend_webhook(raw,headers,secret):error(401,'Invalid Resend webhook signature')
    try:event=json.loads(raw)
    except (ValueError,UnicodeError):error(422,'Invalid Resend webhook payload')
    if not isinstance(event,dict):error(422,'Invalid Resend webhook payload')
    event_type=str(event.get('type') or '')
    data=event.get('data') or {}
    email_id=str(data.get('email_id') or data.get('id') or '')[:120]
    if not email_id:error(422,'Missing Resend email reference')
    row=s.scalar(select(IntegrationOutbox).where(IntegrationOutbox.destination=='resend',IntegrationOutbox.provider_reference==email_id).order_by(IntegrationOutbox.created_at.desc()))
    if not row:return {'received':True,'matched':False}
    if event_type=='email.delivered':
        if row.status!='FAILED':
            row.status='DELIVERED';row.delivered_at=now();row.last_error_type=None
    elif event_type in {'email.bounced','email.complained'}:
        row.status='FAILED';row.last_error_type='Resend'+('Bounce' if event_type.endswith('bounced') else 'Complaint')
        queued=s.scalars(select(Audit).where(Audit.org_id==row.org_id,Audit.action=='communication.email_queued').order_by(Audit.at.desc())).all()
        source=next((x for x in queued if x.detail.get('outbox_id')==row.id),None)
        if source and source.detail.get('recipient_hash'):
            existing=s.scalars(select(Audit).where(Audit.org_id==row.org_id,Audit.action=='communication.email_suppressed').order_by(Audit.at.desc())).all()
            recipient_hash=source.detail['recipient_hash']
            if not any(secrets.compare_digest(str(x.detail.get('recipient_hash','')),recipient_hash) for x in existing):
                s.add(Audit(org_id=row.org_id,actor_id=source.actor_id,action='communication.email_suppressed',detail={'recipient_hash':recipient_hash,'reason':event_type,'source_outbox_id':row.id},at=now()))
    elif event_type=='email.delivery_delayed':
        if row.status not in {'DELIVERED','FAILED'}:row.last_error_type='ResendDeliveryDelayed'
    else:
        return {'received':True,'matched':True,'ignored':True}
    return {'received':True,'matched':True,'status':row.status}


@app.post('/api/v1/integrations/exotel/status')
async def exotel_status_callback(request:Request,s=Depends(db,scope="function")):
    token=request.query_params.get('token','')
    if len(token)<32:error(401,'Invalid callback token')
    raw=await request.body()
    try:
        if request.headers.get('content-type','').startswith('application/json'):
            payload=json.loads(raw)
        else:
            form=urllib.parse.parse_qs(raw.decode('utf-8','strict'))
            payload={k:v[-1] for k,v in form.items() if v}
    except (ValueError,UnicodeError):error(422,'Invalid Exotel callback payload')
    if not isinstance(payload,dict):error(422,'Invalid Exotel callback payload')
    call_sid=str(payload.get('CallSid') or payload.get('call_sid') or '')[:120]
    status=str(payload.get('Status') or payload.get('status') or '').lower()
    if not call_sid or status not in {'queued','in-progress','completed','failed','busy','no-answer'}:error(422,'Invalid call status callback')
    token_hash=hashlib.sha256(token.encode()).hexdigest()
    candidates=s.scalars(select(Audit).where(Audit.action=='intelligence.exotel_call_started').order_by(Audit.at.desc()).limit(500)).all()
    matched=next((x for x in candidates if x.detail.get('call_sid') in (None,call_sid) and secrets.compare_digest(str(x.detail.get('callback_token_hash','')),token_hash)),None)
    if not matched:error(401,'Callback does not match a registered call')
    if not matched.detail.get('call_sid'):matched.detail={**matched.detail,'call_sid':call_sid}
    recent=s.scalars(select(Audit).where(Audit.org_id==matched.org_id,Audit.action=='intelligence.exotel_call_status').order_by(Audit.at.desc()).limit(500)).all()
    prior=next((x for x in recent if x.detail.get('call_sid')==call_sid and x.detail.get('status')==status),None)
    if prior:return {'received':True,'duplicate':True,'status':status}
    safe={'call_sid':call_sid,'status':status,'event_type':str(payload.get('EventType') or '')[:40],'conversation_duration':int(payload.get('ConversationDuration') or 0) if str(payload.get('ConversationDuration') or '').isdigit() else None,'date_updated':str(payload.get('DateUpdated') or '')[:40]}
    s.add(Audit(org_id=matched.org_id,actor_id=matched.actor_id,action='intelligence.exotel_call_status',detail=safe,at=now()))
    return {'received':True,'duplicate':False,'status':status}


@app.get(P+'/intelligence/exotel/calls')
def intelligence_exotel_calls(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','auditor'})
    entries=s.scalars(select(Audit).where(Audit.org_id==ctx[1].org_id,Audit.action.in_(['intelligence.exotel_call_started','intelligence.exotel_call_status'])).order_by(Audit.at.desc()).limit(100)).all()
    return {'events':[{'action':x.action,'detail':{k:v for k,v in x.detail.items() if k not in {'callback_token_hash','stream_token_hash','stream_expires_at'}},'created_at':x.at} for x in entries]}


@app.post('/api/v1/integrations/n8n/callback')
async def n8n_callback(request:Request,s=Depends(db,scope="function")):
    from .provider_integrations import verify_n8n_signature
    from .outbox import accept_callback
    secret=os.getenv('N8N_WEBHOOK_SECRET','')
    raw=await request.body()
    signature=request.headers.get('x-supplymind-signature','')
    if not secret or not verify_n8n_signature(raw,signature,secret):error(401,'Invalid callback signature')
    try:payload=json.loads(raw)
    except (ValueError,UnicodeError):error(422,'Invalid callback payload')
    if not isinstance(payload,dict):error(422,'Invalid callback payload')
    try:return accept_callback(s,payload)
    except LookupError:error(404,'Outbox event not found')
    except ValueError as exc:error(422,str(exc))


@app.post(P+'/intelligence/documents/pdf')
async def intelligence_document_pdf(request:Request,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','procurement','finance','auditor'})
    from .document_intelligence import extract_document
    content=await request.body()
    filename=request.headers.get('x-filename','document.pdf')
    try:result=await asyncio.to_thread(extract_document,content,filename,allow_local_ocr=request.headers.get('x-enable-ocr','false').lower()=='true')
    except ValueError as exc:error(422,str(exc))
    audit(s,ctx,'intelligence.document_extracted',{'document_type':result['document_type'],'pages':result['pages'],'content_sha256':result['content_sha256'],'extracted_field_names':[k for k,v in result['extracted_fields'].items() if v]})
    trace_operation('document-intelligence',ctx[1].org_id,'document_extract',{'pages':result['pages'],'characters':result['character_count']},{'document_type':result['document_type'],'fields_found':sum(v is not None for v in result['extracted_fields'].values())})
    return result

@app.post(P+'/intelligence/documents/reconcile')
def intelligence_reconcile_invoice(data:InvoiceReconciliationRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','procurement','finance','auditor'})
    purchase=s.scalar(select(Purchase).where(Purchase.id==data.purchase_id,Purchase.org_id==ctx[1].org_id))
    if not purchase:error(404,'Purchase record not found in this organization')
    variance=data.invoice_total_paise-purchase.cost_paise
    total_matched=abs(variance)<=data.tolerance_paise
    line_result=None
    lines_matched=True
    if data.invoice_lines:
        offer=s.scalar(select(Offer).where(Offer.id==purchase.offer_id,Offer.org_id==ctx[1].org_id))
        product=s.scalar(select(Product).where(Product.id==offer.product_id,Product.org_id==ctx[1].org_id)) if offer else None
        invoice_quantity=sum(line.quantity for line in data.invoice_lines)
        invoice_skus={line.sku.strip().casefold() for line in data.invoice_lines}
        expected_unit=round(purchase.cost_paise/purchase.quantity) if purchase.quantity else 0
        sku_match=bool(product and invoice_skus=={product.sku.casefold()})
        quantity_match=invoice_quantity==purchase.quantity
        price_match=all(abs(line.unit_price_paise-expected_unit)<=data.tolerance_paise for line in data.invoice_lines)
        lines_matched=sku_match and quantity_match and price_match
        line_result={'expected_sku':product.sku if product else None,'invoice_skus':sorted(invoice_skus),'expected_quantity':purchase.quantity,'invoice_quantity':invoice_quantity,'expected_unit_price_paise':expected_unit,'unit_price_match':price_match,'sku_match':sku_match,'quantity_match':quantity_match}
    matched=total_matched and lines_matched
    result={'purchase_id':purchase.id,'invoice_number':data.invoice_number,'recorded_purchase_total_paise':purchase.cost_paise,'invoice_total_paise':data.invoice_total_paise,'variance_paise':variance,'tolerance_paise':data.tolerance_paise,'line_item_check':line_result,'status':'MATCHED' if matched else 'REVIEW_REQUIRED','human_approval_required':True,'limitations':['Compares the entered invoice total with one persisted purchase record only','Line-item checks compare SKU, aggregate quantity and unit price for the single product on the purchase record','Does not verify tax components, supplier identity, goods receipt or payment status','No purchase, inventory or payment record is changed']}
    audit(s,ctx,'intelligence.invoice_purchase_reconciled',{'purchase_id':purchase.id,'variance_paise':variance,'status':result['status'],'invoice_number_present':bool(data.invoice_number)})
    trace_operation('invoice-po-reconciliation',ctx[1].org_id,'invoice_reconcile',{'purchase_id':purchase.id},{'variance_paise':variance,'status':result['status']})
    return result


@app.get(P+'/intelligence/executive-report')
def intelligence_executive_report(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','finance','auditor'})
    from .executive_reporting import build_executive_report
    result=build_executive_report(s,ctx[1].org_id)
    audit(s,ctx,'intelligence.executive_report_generated',{'kpis':result['kpis']})
    trace_operation('executive-report',ctx[1].org_id,'executive_report',{'organization_id':ctx[1].org_id},{'open_orders':result['kpis']['open_orders'],'open_disruptions':result['kpis']['open_disruptions']})
    return result



@app.get(P+'/intelligence/executive-report.pdf')
def intelligence_executive_report_pdf(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','finance','auditor'})
    from .executive_reporting import build_executive_report, render_executive_report_pdf
    report=build_executive_report(s,ctx[1].org_id)
    try:content=render_executive_report_pdf(report)
    except Exception as exc:
        log.warning("executive_pdf_render_failed error_type=%s",type(exc).__name__)
        error(503,'Executive PDF export is temporarily unavailable')
    audit(s,ctx,'intelligence.executive_report_pdf_exported',{'kpis':report['kpis']})
    return Response(content=content,media_type='application/pdf',headers={'Content-Disposition':'attachment; filename="supplymind-executive-brief.pdf"','Cache-Control':'no-store'})


@app.post(P+'/communications/consent')
def communication_consent(data:CommunicationConsentRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'})
    recipient=data.recipient.strip()
    if not re.fullmatch(r'\+[1-9][0-9]{7,14}',recipient):error(422,'Recipient must be an E.164 phone number')
    if data.opted_in and not data.consent_confirmed:error(422,'Explicit recipient consent confirmation is required')
    key=digest(data.channel+':'+recipient)
    row=s.scalar(select(CommunicationConsent).where(CommunicationConsent.org_id==ctx[1].org_id,CommunicationConsent.channel==data.channel,CommunicationConsent.recipient_hash==key))
    if row:
        row.opted_in=data.opted_in;row.consent_source=data.consent_source;row.updated_by=ctx[0].id;row.updated_at=now()
    else:
        row=CommunicationConsent(org_id=ctx[1].org_id,channel=data.channel,recipient_hash=key,opted_in=data.opted_in,consent_source=data.consent_source,updated_by=ctx[0].id,updated_at=now());s.add(row)
    audit(s,ctx,'communication.consent_updated',{'channel':data.channel,'recipient_hash':key,'opted_in':data.opted_in,'source':data.consent_source})
    return {'channel':data.channel,'opted_in':row.opted_in,'recipient_reference':key,'recipient_value_stored':'hash_only'}

@app.post(P+'/communications/messages',status_code=202)
def communication_queue_message(data:OperationalMessageRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'})
    if not data.confirm_send:error(422,'Explicit send confirmation is required')
    if not re.fullmatch(r'\+[1-9][0-9]{7,14}',data.recipient):error(422,'Recipient must be an E.164 phone number')
    key=digest(data.channel+':'+data.recipient)
    consent=s.scalar(select(CommunicationConsent).where(CommunicationConsent.org_id==ctx[1].org_id,CommunicationConsent.channel==data.channel,CommunicationConsent.recipient_hash==key))
    if not consent or not consent.opted_in:error(403,'Recipient has not opted in or has opted out')
    idem='twilio:'+data.idempotency_key
    recipient=('whatsapp:' if data.channel=='whatsapp' else '')+data.recipient
    message_payload={'channel':data.channel,'to':recipient,'body':data.body}
    prior=s.scalar(select(IntegrationOutbox).where(IntegrationOutbox.org_id==ctx[1].org_id,IntegrationOutbox.idempotency_key==idem))
    if prior:
        if prior.payload!=message_payload:error(409,'Idempotency key was already used with different message content')
        return {'outbox_id':prior.id,'status':prior.status,'duplicate_request':True}
    row=IntegrationOutbox(org_id=ctx[1].org_id,event_type='communication.message_requested',destination='twilio',payload=message_payload,idempotency_key=idem,status='PENDING',attempts=0,next_attempt_at=now(),created_at=now())
    s.add(row);s.flush()
    audit(s,ctx,'communication.message_queued',{'outbox_id':row.id,'channel':data.channel,'recipient_hash':key,'body_characters':len(data.body)})
    return {'outbox_id':row.id,'status':'PENDING','channel':data.channel,'delivery':'queued; worker and provider configuration required'}


@app.post(P+'/communications/emails',status_code=202)
def communication_queue_email(data:OperationalEmailRequest,ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager'})
    if not data.confirm_send:error(422,'Explicit email queue confirmation is required')
    recipient=data.recipient.strip().lower()
    if len(recipient)>254 or recipient.count("@")!=1 or any(ch.isspace() for ch in recipient) or "." not in recipient.rsplit("@",1)[-1] or recipient.startswith("@") or recipient.endswith("."):error(422,"A valid email recipient is required")
    recipient_hash=hashlib.sha256(recipient.encode()).hexdigest()
    suppression_rows=s.scalars(select(Audit).where(Audit.org_id==ctx[1].org_id,Audit.action=='communication.email_suppressed').order_by(Audit.at.desc())).all()
    if any(secrets.compare_digest(str(x.detail.get('recipient_hash','')),recipient_hash) for x in suppression_rows):
        error(409,'This recipient is suppressed after a bounce or complaint')
    idem='resend:'+data.idempotency_key
    payload={'to':recipient,'subject':data.subject.strip(),'html':'<pre style="white-space:pre-wrap;font-family:Arial,sans-serif">'+html_escape(data.body)+'</pre>'}
    prior=s.scalar(select(IntegrationOutbox).where(IntegrationOutbox.org_id==ctx[1].org_id,IntegrationOutbox.idempotency_key==idem))
    if prior:
        if prior.payload!=payload:error(409,'Idempotency key was already used with different email content')
        return {'outbox_id':prior.id,'status':prior.status,'duplicate_request':True}
    row=IntegrationOutbox(org_id=ctx[1].org_id,event_type='communication.email_requested',destination='resend',payload=payload,idempotency_key=idem,status='PENDING',attempts=0,next_attempt_at=now(),created_at=now())
    s.add(row);s.flush()
    audit(s,ctx,'communication.email_queued',{'outbox_id':row.id,'recipient_domain':recipient.rsplit('@',1)[-1],'recipient_hash':recipient_hash,'subject_characters':len(data.subject),'body_characters':len(data.body)})
    return {'outbox_id':row.id,'status':'PENDING','delivery':'queued; Resend worker and verified sender required'}


@app.get(P+'/communications/outbox')
def communication_outbox(limit:int=Query(default=30,ge=1,le=100),ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    guard(ctx,{'admin','manager','auditor'})
    rows=s.scalars(select(IntegrationOutbox).where(IntegrationOutbox.org_id==ctx[1].org_id,IntegrationOutbox.destination.in_(('twilio','resend'))).order_by(IntegrationOutbox.created_at.desc()).limit(limit)).all()
    return {'messages':[{'id':x.id,'destination':x.destination,'event_type':x.event_type,'status':x.status,'attempts':x.attempts,'created_at':x.created_at,'delivered_at':x.delivered_at,'last_error_type':x.last_error_type} for x in rows]}


async def _verified_twilio_form(request:Request):
    from urllib.parse import parse_qs
    from .provider_integrations import verify_twilio_signature
    token=os.getenv('TWILIO_AUTH_TOKEN','')
    base=os.getenv('PUBLIC_BASE_URL','').rstrip('/')
    if not token or not base.startswith('https://'):error(503,'Twilio callback verification is not configured')
    raw=await request.body()
    try:params={k:v[-1] for k,v in parse_qs(raw.decode('utf-8'),keep_blank_values=True).items()}
    except UnicodeDecodeError:error(422,'Invalid callback body')
    url=base+request.url.path
    if request.url.query:url+='?'+request.url.query
    if not verify_twilio_signature(url,params,request.headers.get('x-twilio-signature',''),token):error(401,'Invalid Twilio callback signature')
    return params

@app.post('/api/v1/integrations/twilio/inbound')
async def twilio_inbound(request:Request,s=Depends(db,scope="function")):
    params=await _verified_twilio_form(request)
    sender=params.get('From','')
    recipient=params.get('To','')
    body=params.get('Body','').strip().upper()
    channel='whatsapp' if sender.startswith('whatsapp:') or recipient.startswith('whatsapp:') else 'sms'
    sender=sender.removeprefix('whatsapp:')
    if not re.fullmatch(r'\+[1-9][0-9]{7,14}',sender):error(422,'Invalid sender number')
    if body in {'STOP','STOPALL','UNSUBSCRIBE','CANCEL','END','QUIT'}:
        opted_in=False
    elif body in {'START','UNSTOP','SUBSCRIBE'}:
        opted_in=True
    else:
        return Response(content='<Response/>',media_type='application/xml')
    recipient_hash=digest(channel+':'+sender)
    matches=s.scalars(select(CommunicationConsent).where(CommunicationConsent.channel==channel,CommunicationConsent.recipient_hash==recipient_hash)).all()
    # STOP applies globally to every tenant consent for this sender. START is
    # re-enabled only when the recipient maps to one unambiguous tenant record.
    targets=matches if not opted_in else (matches if len(matches)==1 else [])
    for row in targets:
        row.opted_in=opted_in
        row.consent_source='twilio_keyword'
        row.updated_at=now()
        if not opted_in:
            pending=s.scalars(select(IntegrationOutbox).where(IntegrationOutbox.org_id==row.org_id,IntegrationOutbox.destination=='twilio',IntegrationOutbox.status=='PENDING').with_for_update()).all()
            expected=('whatsapp:' if channel=='whatsapp' else '')+sender
            for message_row in pending:
                if str(message_row.payload.get('to',''))==expected:
                    message_row.status='CANCELLED'
                    message_row.last_error_type='RecipientOptedOut'
    message='You have been unsubscribed from SupplyMind messages.' if not opted_in else 'You are subscribed to SupplyMind messages.'
    return Response(content='<Response><Message>'+message+'</Message></Response>',media_type='application/xml')

@app.post('/api/v1/integrations/twilio/status')
async def twilio_status(request:Request,s=Depends(db,scope="function")):
    params=await _verified_twilio_form(request)
    outbox_id=request.query_params.get('outbox_id','')
    row=s.get(IntegrationOutbox,outbox_id)
    if not row or row.destination!='twilio':error(404,'Message reference not found')
    sid=params.get('MessageSid') or params.get('SmsSid')
    if sid and row.provider_reference and sid!=row.provider_reference:error(409,'Provider message reference mismatch')
    status_value=params.get('MessageStatus') or params.get('SmsStatus','').lower()
    if sid:row.provider_reference=sid[:120]
    if status_value=='delivered':
        row.status='DELIVERED';row.delivered_at=now();row.last_error_type=None
    elif status_value in {'failed','undelivered'}:
        row.status='FAILED';row.last_error_type='ProviderDeliveryFailure'
    return {'outbox_id':row.id,'status':row.status}
