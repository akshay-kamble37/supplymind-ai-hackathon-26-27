"""Inventory reservation ledger, internal quotation requests and business rules."""
from alembic import op
import sqlalchemy as sa
revision="0008_lifecycle"
down_revision="0007_notifications"
branch_labels=None
depends_on=None
def c(name,typ): return sa.Column(name,typ,nullable=False)
def fk(name,table): return sa.Column(name,sa.String(36),sa.ForeignKey(table+'.id'),nullable=False)
def make(name,*cols):
    op.create_table(name,sa.Column('id',sa.String(36),primary_key=True),fk('org_id','organizations'),*cols)
    op.create_index('ix_'+name+'_org_id',name,['org_id'])
def upgrade():
    make('manual_reservations',fk('stock_id','inventory'),fk('order_id','orders'),c('quantity',sa.Integer()),c('status',sa.String(30)),fk('creator_id','users'),c('request_key',sa.String(80)),c('created_at',sa.Integer()),sa.UniqueConstraint('org_id','request_key'),sa.CheckConstraint('quantity > 0'))
    make('quote_requests',fk('supplier_id','suppliers'),fk('product_id','products'),c('quantity',sa.Integer()),c('deadline_days',sa.Integer()),c('status',sa.String(30)),fk('creator_id','users'),c('request_key',sa.String(80)),c('created_at',sa.Integer()),sa.UniqueConstraint('org_id','request_key'),sa.CheckConstraint('quantity > 0 AND deadline_days > 0'))
    make('business_rules',fk('product_id','products'),c('daily_demand',sa.Integer()),c('replenishment_days',sa.Integer()),c('safety_stock',sa.Integer()),c('penalty_paise_per_unit_day',sa.BigInteger()),sa.UniqueConstraint('org_id','product_id'),sa.CheckConstraint('daily_demand >= 0 AND replenishment_days >= 0 AND safety_stock >= 0 AND penalty_paise_per_unit_day >= 0'))
def downgrade():
    for name in ('business_rules','quote_requests','manual_reservations'):
        op.drop_index('ix_'+name+'_org_id',table_name=name);op.drop_table(name)
