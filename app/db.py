import os, uuid
from datetime import datetime, timezone
from sqlalchemy import create_engine, event, String, Integer, BigInteger, ForeignKey, UniqueConstraint, CheckConstraint, JSON, Text, ForeignKeyConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
HOSTED_DATABASE=os.getenv('RENDER','').lower()=='true' or os.getenv('APP_ENV') in ('hosted_demo','production')
URL=os.getenv('DATABASE_URL')
if not URL and not HOSTED_DATABASE:
 from .local_database import default_url
 URL=default_url()
URL=URL or ''
if HOSTED_DATABASE and not URL.startswith(('postgresql://','postgresql+psycopg://')):
 raise RuntimeError('Hosted service requires an explicitly configured PostgreSQL database')
if URL.startswith('postgresql://'): URL=URL.replace('postgresql://','postgresql+psycopg://',1)
from .database_transport import connect_options
# Bound hosted connection consumption; never retry transactions implicitly.
def pool_setting(name, default, minimum, maximum):
 value=int(os.getenv(name,str(default)))
 if not minimum<=value<=maximum:
  raise RuntimeError(name+' outside supported range')
 return value

pool_options={}
if URL.startswith('postgresql+'):
 pool_options={
  'pool_size':pool_setting('DB_POOL_SIZE',3,1,20),
  'max_overflow':pool_setting('DB_MAX_OVERFLOW',2,0,20),
  'pool_timeout':pool_setting('DB_POOL_TIMEOUT',10,1,60),
  'pool_recycle':pool_setting('DB_POOL_RECYCLE',300,30,3600),
  'pool_use_lifo':True,
 }
engine=create_engine(URL, pool_pre_ping=True, hide_parameters=True, connect_args=connect_options(URL,HOSTED_DATABASE), **pool_options)
if URL.startswith('sqlite'):
 @event.listens_for(engine,'connect')
 def fk(conn,_):
  conn.execute('PRAGMA foreign_keys=ON')
  conn.execute('PRAGMA busy_timeout=10000')
Session=sessionmaker(engine,expire_on_commit=False)
def uid(): return str(uuid.uuid4())
def now(): return int(datetime.now(timezone.utc).timestamp())
class Base(DeclarativeBase): pass
class ID:
 id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
class OrgID:
 org_id:Mapped[str]=mapped_column(ForeignKey('organizations.id'),index=True)
class User(ID,Base):
 __tablename__='users'
 email:Mapped[str]=mapped_column(String(254),unique=True)
 name:Mapped[str]=mapped_column(String(120))
 password_hash:Mapped[str]=mapped_column(Text)
 email_verified_at:Mapped[int|None]=mapped_column(nullable=True)
class Organization(ID,Base):
 __tablename__='organizations'
 name:Mapped[str]=mapped_column(String(120))
 budget_paise:Mapped[int]=mapped_column(BigInteger,default=0)
 committed_paise:Mapped[int]=mapped_column(BigInteger,default=0)
 demo:Mapped[bool]=mapped_column(default=False)
 __table_args__=(CheckConstraint('budget_paise >= 0 AND committed_paise >= 0 AND committed_paise <= budget_paise'),)
class Membership(ID,OrgID,Base):
 __tablename__='memberships'
 user_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
 role:Mapped[str]=mapped_column(String(30))
 __table_args__=(UniqueConstraint('org_id','user_id'),)
class AuthIdentity(ID,Base):
 __tablename__='auth_identities'
 user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
 provider:Mapped[str]=mapped_column(String(30))
 subject:Mapped[str]=mapped_column(String(255))
 created_at:Mapped[int]=mapped_column(default=now)
 __table_args__=(UniqueConstraint('provider','subject'),UniqueConstraint('user_id','provider'))
class LoginSession(Base):
 __tablename__='sessions'
 token_hash:Mapped[str]=mapped_column(String(64),primary_key=True)
 user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
 expires:Mapped[int]
class Invitation(ID,OrgID,Base):
 __tablename__='invitations'
 email:Mapped[str]=mapped_column(String(254))
 token_hash:Mapped[str]=mapped_column(String(64),unique=True)
 role:Mapped[str]=mapped_column(String(30))
 expires:Mapped[int]
 used:Mapped[bool]=mapped_column(default=False)
class Product(ID,OrgID,Base):
 __tablename__='products'
 sku:Mapped[str]=mapped_column(String(60))
 name:Mapped[str]=mapped_column(String(120))
 __table_args__=(UniqueConstraint('org_id','sku'),)
class Warehouse(ID,OrgID,Base):
 __tablename__='warehouses'
 name:Mapped[str]=mapped_column(String(120))
class Stock(ID,OrgID,Base):
 __tablename__='inventory'
 product_id:Mapped[str]=mapped_column(ForeignKey('products.id'))
 warehouse_id:Mapped[str]=mapped_column(ForeignKey('warehouses.id'))
 quantity:Mapped[int]
 reserved:Mapped[int]=mapped_column(default=0)
 __table_args__=(UniqueConstraint('org_id','product_id','warehouse_id'),CheckConstraint('quantity >= 0 AND reserved >= 0 AND reserved <= quantity'))
class Supplier(ID,OrgID,Base):
 __tablename__='suppliers'
 name:Mapped[str]=mapped_column(String(120))
 active:Mapped[bool]=mapped_column(default=True)
class Offer(ID,OrgID,Base):
 __tablename__='offers'
 supplier_id:Mapped[str]=mapped_column(ForeignKey('suppliers.id'))
 product_id:Mapped[str]=mapped_column(ForeignKey('products.id'))
 price_paise:Mapped[int]=mapped_column(BigInteger)
 capacity:Mapped[int]
 lead_days:Mapped[int]
 __table_args__=(UniqueConstraint('org_id','supplier_id','product_id'),CheckConstraint('price_paise > 0 AND capacity >= 0 AND lead_days >= 0'))
class Customer(ID,OrgID,Base):
 __tablename__='customers'
 name:Mapped[str]=mapped_column(String(120))
 code:Mapped[str]=mapped_column(String(60))
 active:Mapped[bool]=mapped_column(default=True)
 __table_args__=(UniqueConstraint('org_id','code'),UniqueConstraint('org_id','id'))
class Order(ID,OrgID,Base):
 __tablename__='orders'
 customer:Mapped[str]=mapped_column(String(120))
 customer_id:Mapped[str|None]=mapped_column(String(36),nullable=True,index=True)
 product_id:Mapped[str]=mapped_column(ForeignKey('products.id'))
 quantity:Mapped[int]
 deadline_days:Mapped[int]
 status:Mapped[str]=mapped_column(String(40),default='OPEN')
 __table_args__=(CheckConstraint('quantity > 0 AND deadline_days > 0'),ForeignKeyConstraint(['org_id','customer_id'],['customers.org_id','customers.id'],name='fk_orders_customer_tenant'))
class Disruption(ID,OrgID,Base):
 __tablename__='disruptions'
 order_id:Mapped[str]=mapped_column(ForeignKey('orders.id'))
 kind:Mapped[str]=mapped_column(String(40))
 status:Mapped[str]=mapped_column(String(40),default='OPEN')
class Plan(ID,OrgID,Base):
 __tablename__='plans'
 order_id:Mapped[str]=mapped_column(ForeignKey('orders.id'))
 creator_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
 approver_id:Mapped[str|None]=mapped_column(ForeignKey('users.id'),nullable=True)
 status:Mapped[str]=mapped_column(String(40))
 fingerprint:Mapped[str]=mapped_column(String(64))
 proposal:Mapped[dict]=mapped_column(JSON)
 expires:Mapped[int]
class Purchase(ID,OrgID,Base):
 __tablename__='purchases'
 plan_id:Mapped[str]=mapped_column(ForeignKey('plans.id'))
 offer_id:Mapped[str]=mapped_column(ForeignKey('offers.id'))
 quantity:Mapped[int]
 cost_paise:Mapped[int]=mapped_column(BigInteger)
 __table_args__=(UniqueConstraint('plan_id','offer_id'),)
class Reservation(ID,OrgID,Base):
 __tablename__='reservations'
 plan_id:Mapped[str]=mapped_column(ForeignKey('plans.id'))
 stock_id:Mapped[str]=mapped_column(ForeignKey('inventory.id'))
 quantity:Mapped[int]
 __table_args__=(UniqueConstraint('plan_id','stock_id'),)
class Shipment(ID,OrgID,Base):
 __tablename__='shipments'
 plan_id:Mapped[str]=mapped_column(ForeignKey('plans.id'),unique=True)
 order_id:Mapped[str]=mapped_column(ForeignKey('orders.id'))
 quantity:Mapped[int]
 status:Mapped[str]=mapped_column(String(40),default='PLANNED')
class Audit(ID,OrgID,Base):
 __tablename__='audit'
 actor_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
 action:Mapped[str]=mapped_column(String(80))
 detail:Mapped[dict]=mapped_column(JSON)
 at:Mapped[int]=mapped_column(default=now)

class AuthRateLimit(Base):
    __tablename__ = 'auth_rate_limits'
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    attempts: Mapped[int]
    expires: Mapped[int] = mapped_column(index=True)
    __table_args__ = (CheckConstraint('attempts > 0'),)

class BusinessOperation(ID,OrgID,Base):
    __tablename__='business_operations'
    kind:Mapped[str]=mapped_column(String(40))
    status:Mapped[str]=mapped_column(String(40))
    payload:Mapped[dict]=mapped_column(JSON)
    result:Mapped[dict|None]=mapped_column(JSON,nullable=True)
    creator_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    approver_id:Mapped[str|None]=mapped_column(ForeignKey('users.id'),nullable=True)
    created_at:Mapped[int]=mapped_column(default=now)
    request_key:Mapped[str]=mapped_column(String(80))
    __table_args__=(UniqueConstraint('org_id','request_key'),)
class StockMovement(ID,OrgID,Base):
    __tablename__='stock_movements'
    operation_id:Mapped[str]=mapped_column(ForeignKey('business_operations.id'))
    stock_id:Mapped[str]=mapped_column(ForeignKey('inventory.id'))
    delta:Mapped[int]
    at:Mapped[int]=mapped_column(default=now)
    __table_args__=(UniqueConstraint('operation_id','stock_id'),CheckConstraint('delta <> 0'))
class TransportProvider(ID,OrgID,Base):
    __tablename__='transport_providers'
    name:Mapped[str]=mapped_column(String(120))
    capacity:Mapped[int]
    cost_paise:Mapped[int]=mapped_column(BigInteger)
    lead_days:Mapped[int]
    __table_args__=(CheckConstraint('capacity > 0 AND cost_paise >= 0 AND lead_days >= 0'),UniqueConstraint('org_id','name'))
class ShipmentEvent(ID,OrgID,Base):
    __tablename__='shipment_events'
    shipment_id:Mapped[str]=mapped_column(ForeignKey('shipments.id'))
    operation_id:Mapped[str]=mapped_column(ForeignKey('business_operations.id'),unique=True)
    status:Mapped[str]=mapped_column(String(40))
    at:Mapped[int]=mapped_column(default=now)
class SimulationRecord(ID,OrgID,Base):
    __tablename__='simulation_records'
    order_id:Mapped[str]=mapped_column(ForeignKey('orders.id'))
    scenario:Mapped[dict]=mapped_column(JSON)
    result:Mapped[dict]=mapped_column(JSON)
    created_at:Mapped[int]=mapped_column(default=now)
class AgentRun(ID,OrgID,Base):
    __tablename__='agent_runs'
    order_id:Mapped[str]=mapped_column(ForeignKey('orders.id'))
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    request:Mapped[str]=mapped_column(Text)
    locale:Mapped[str]=mapped_column(String(12))
    status:Mapped[str]=mapped_column(String(40))
    result:Mapped[dict]=mapped_column(JSON)
    created_at:Mapped[int]=mapped_column(default=now)

class KnowledgeDocument(ID,OrgID,Base):
    __tablename__='knowledge_documents'
    title:Mapped[str]=mapped_column(String(200))
    content_hash:Mapped[str]=mapped_column(String(64))
    created_by:Mapped[str]=mapped_column(ForeignKey('users.id'))
    created_at:Mapped[int]=mapped_column(default=now)
    __table_args__=(UniqueConstraint('org_id','content_hash'),)
class KnowledgeChunk(ID,OrgID,Base):
    __tablename__='knowledge_chunks'
    document_id:Mapped[str]=mapped_column(ForeignKey('knowledge_documents.id'))
    sequence:Mapped[int]
    content:Mapped[str]=mapped_column(Text)
    embedding:Mapped[list|None]=mapped_column(JSON,nullable=True)
    embedding_model:Mapped[str|None]=mapped_column(String(120),nullable=True)
    __table_args__=(UniqueConstraint('document_id','sequence'),)

class Notification(ID,OrgID,Base):
    __tablename__='notifications'
    recipient_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    sender_id:Mapped[str|None]=mapped_column(ForeignKey('users.id'),nullable=True)
    kind:Mapped[str]=mapped_column(String(40))
    title:Mapped[str]=mapped_column(String(160))
    message:Mapped[str]=mapped_column(Text)
    reference_id:Mapped[str|None]=mapped_column(String(36),nullable=True)
    request_key:Mapped[str]=mapped_column(String(100))
    created_at:Mapped[int]=mapped_column(default=now)
    read_at:Mapped[int|None]=mapped_column(nullable=True)
    __table_args__=(UniqueConstraint('org_id','recipient_id','request_key'),)

class ManualReservation(ID,OrgID,Base):
    __tablename__='manual_reservations'
    stock_id:Mapped[str]=mapped_column(ForeignKey('inventory.id'))
    order_id:Mapped[str]=mapped_column(ForeignKey('orders.id'))
    quantity:Mapped[int]
    status:Mapped[str]=mapped_column(String(30))
    creator_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    request_key:Mapped[str]=mapped_column(String(80))
    created_at:Mapped[int]=mapped_column(default=now)
    __table_args__=(UniqueConstraint('org_id','request_key'),CheckConstraint('quantity > 0'))
class QuoteRequest(ID,OrgID,Base):
    __tablename__='quote_requests'
    supplier_id:Mapped[str]=mapped_column(ForeignKey('suppliers.id'))
    product_id:Mapped[str]=mapped_column(ForeignKey('products.id'))
    quantity:Mapped[int]
    deadline_days:Mapped[int]
    status:Mapped[str]=mapped_column(String(30))
    creator_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    request_key:Mapped[str]=mapped_column(String(80))
    created_at:Mapped[int]=mapped_column(default=now)
    __table_args__=(UniqueConstraint('org_id','request_key'),CheckConstraint('quantity > 0 AND deadline_days > 0'))
class BusinessRule(ID,OrgID,Base):
    __tablename__='business_rules'
    product_id:Mapped[str]=mapped_column(ForeignKey('products.id'))
    daily_demand:Mapped[int]
    replenishment_days:Mapped[int]
    safety_stock:Mapped[int]
    penalty_paise_per_unit_day:Mapped[int]=mapped_column(BigInteger)
    __table_args__=(UniqueConstraint('org_id','product_id'),CheckConstraint('daily_demand >= 0 AND replenishment_days >= 0 AND safety_stock >= 0 AND penalty_paise_per_unit_day >= 0'))

class ShipmentSchedule(ID,OrgID,Base):
    __tablename__='shipment_schedules'
    shipment_id:Mapped[str]=mapped_column(ForeignKey('shipments.id'))
    provider_id:Mapped[str]=mapped_column(ForeignKey('transport_providers.id'))
    operation_id:Mapped[str]=mapped_column(ForeignKey('business_operations.id'),unique=True)
    ready_days:Mapped[int]
    arrival_days:Mapped[int]
    cost_paise:Mapped[int]=mapped_column(BigInteger)
    created_at:Mapped[int]=mapped_column(default=now)
    __table_args__=(CheckConstraint('ready_days >= 0 AND arrival_days >= ready_days AND cost_paise >= 0'),)

class WorkflowJob(ID,OrgID,Base):
    __tablename__='workflow_jobs'
    order_id:Mapped[str]=mapped_column(ForeignKey('orders.id'))
    requested_by:Mapped[str]=mapped_column(ForeignKey('users.id'))
    workflow:Mapped[str]=mapped_column(String(30))
    status:Mapped[str]=mapped_column(String(30))
    snapshot_hash:Mapped[str]=mapped_column(String(64))
    run_id:Mapped[str|None]=mapped_column(ForeignKey('agent_runs.id'),nullable=True)
    created_at:Mapped[int]=mapped_column(default=now)
    completed_at:Mapped[int|None]=mapped_column(nullable=True)
    __table_args__=(UniqueConstraint('org_id','order_id','workflow','snapshot_hash'),)

class AccountToken(Base):
    __tablename__='account_tokens'
    token_hash:Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    purpose:Mapped[str]=mapped_column(String(30))
    expires:Mapped[int]
    used_at:Mapped[int|None]=mapped_column(nullable=True)

class DomainEvent(ID,OrgID,Base):
    __tablename__='domain_events'
    actor_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    event_type:Mapped[str]=mapped_column(String(80))
    payload:Mapped[dict]=mapped_column(JSON)
    status:Mapped[str]=mapped_column(String(20),default='PENDING')
    created_at:Mapped[int]=mapped_column(default=now)
    processed_at:Mapped[int|None]=mapped_column(nullable=True)
    __table_args__=(CheckConstraint("status IN ('PENDING','PROCESSED','SKIPPED')"),)

class RouteMatrix(ID,OrgID,Base):
    __tablename__='route_matrices'
    name:Mapped[str]=mapped_column(String(120))
    matrix:Mapped[dict]=mapped_column(JSON)
    creator_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    created_at:Mapped[int]=mapped_column(default=now)
class SupplierPerformance(ID,OrgID,Base):
    __tablename__='supplier_performance'
    supplier_id:Mapped[str]=mapped_column(ForeignKey('suppliers.id'))
    promised_day:Mapped[int]
    received_day:Mapped[int]
    ordered_units:Mapped[int]
    accepted_units:Mapped[int]
    reference:Mapped[str]=mapped_column(String(100))
    __table_args__=(UniqueConstraint('org_id','supplier_id','reference'),CheckConstraint('promised_day >= 0 AND received_day >= 0 AND ordered_units > 0 AND accepted_units >= 0 AND accepted_units <= ordered_units'))
class TwinSnapshot(ID,OrgID,Base):
    __tablename__='twin_snapshots'
    order_id:Mapped[str]=mapped_column(ForeignKey('orders.id'))
    snapshot_hash:Mapped[str]=mapped_column(String(64))
    graph:Mapped[dict]=mapped_column(JSON)
    source:Mapped[dict]=mapped_column(JSON)
    created_at:Mapped[int]=mapped_column(default=now)
    __table_args__=(UniqueConstraint('org_id','order_id','snapshot_hash'),)

class Conversation(ID,OrgID,Base):
    __tablename__='conversations'
    owner_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    title:Mapped[str]=mapped_column(String(120))
    created_at:Mapped[int]=mapped_column(default=now)
class ConversationTurn(ID,OrgID,Base):
    __tablename__='conversation_turns'
    conversation_id:Mapped[str]=mapped_column(ForeignKey('conversations.id'))
    run_id:Mapped[str]=mapped_column(ForeignKey('agent_runs.id'),unique=True)
    sequence:Mapped[int]
    created_at:Mapped[int]=mapped_column(default=now)
    __table_args__=(UniqueConstraint('conversation_id','sequence'),)

class McpCredential(ID,OrgID,Base):
    __tablename__='mcp_credentials'
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    token_hash:Mapped[str]=mapped_column(String(64),unique=True)
    name:Mapped[str]=mapped_column(String(120))
    expires:Mapped[int]
    revoked_at:Mapped[int|None]=mapped_column(nullable=True)
    created_at:Mapped[int]=mapped_column(default=now)

class PurchaseReceipt(ID,OrgID,Base):
    __tablename__='purchase_receipts'
    purchase_id:Mapped[str]=mapped_column(ForeignKey('purchases.id'))
    stock_id:Mapped[str]=mapped_column(ForeignKey('inventory.id'))
    operation_id:Mapped[str]=mapped_column(ForeignKey('business_operations.id'),unique=True)
    quantity:Mapped[int]
    created_at:Mapped[int]=mapped_column(default=now)
    __table_args__=(CheckConstraint('quantity > 0'),)


class SalesObservation(ID,OrgID,Base):
    __tablename__='sales_observations'
    product_id:Mapped[str]=mapped_column(ForeignKey('products.id'))
    warehouse_id:Mapped[str]=mapped_column(ForeignKey('warehouses.id'))
    period:Mapped[int]
    units:Mapped[int]
    source:Mapped[str]=mapped_column(String(40),default='manual')
    __table_args__=(UniqueConstraint('org_id','product_id','warehouse_id','period',name='uq_sales_observation_period'),CheckConstraint('period >= 0 AND units >= 0'))

class IntegrationOutbox(ID,OrgID,Base):
    __tablename__='integration_outbox'
    event_type:Mapped[str]=mapped_column(String(100))
    destination:Mapped[str]=mapped_column(String(30))
    payload:Mapped[dict]=mapped_column(JSON)
    idempotency_key:Mapped[str]=mapped_column(String(100))
    status:Mapped[str]=mapped_column(String(20),default='PENDING')
    attempts:Mapped[int]=mapped_column(default=0)
    next_attempt_at:Mapped[int]=mapped_column(default=0)
    last_error_type:Mapped[str|None]=mapped_column(String(80),nullable=True)
    provider_reference:Mapped[str|None]=mapped_column(String(120),nullable=True)
    created_at:Mapped[int]=mapped_column(default=now)
    delivered_at:Mapped[int|None]=mapped_column(nullable=True)
    __table_args__=(UniqueConstraint('org_id','idempotency_key',name='uq_outbox_org_idempotency'),CheckConstraint('attempts >= 0'),CheckConstraint("status IN ('PENDING','SENT','DELIVERED','FAILED','CANCELLED')"))

class CommunicationConsent(ID,OrgID,Base):
    __tablename__='communication_consents'
    channel:Mapped[str]=mapped_column(String(20))
    recipient_hash:Mapped[str]=mapped_column(String(64))
    opted_in:Mapped[bool]
    consent_source:Mapped[str]=mapped_column(String(80))
    updated_by:Mapped[str]=mapped_column(ForeignKey('users.id'))
    updated_at:Mapped[int]=mapped_column(default=now)
    __table_args__=(UniqueConstraint('org_id','channel','recipient_hash',name='uq_communication_consent'),CheckConstraint("channel IN ('sms','whatsapp')"))
