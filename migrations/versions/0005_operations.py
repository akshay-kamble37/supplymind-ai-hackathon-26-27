"""Operational records and workflow persistence."""
from alembic import op
import sqlalchemy as sa
revision="0005_operations"
down_revision="0004_customers"
branch_labels=None
depends_on=None
def common():
    return [sa.Column('id',sa.String(36),primary_key=True),sa.Column('org_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False)]
def fk(name,table,nullable=False,unique=False):
    return sa.Column(name,sa.String(36),sa.ForeignKey(table+'.id'),nullable=nullable,unique=unique)
def col(name,kind,nullable=False):
    return sa.Column(name,kind,nullable=nullable)
def make(name,*args):
    op.create_table(name,*common(),*args)
    op.create_index('ix_'+name+'_org_id',name,['org_id'])
def upgrade():
    make('business_operations',col('kind',sa.String(40)),col('status',sa.String(40)),col('payload',sa.JSON()),col('result',sa.JSON(),True),fk('creator_id','users'),fk('approver_id','users',True),col('created_at',sa.Integer()),col('request_key',sa.String(80)),sa.UniqueConstraint('org_id','request_key'))
    make('stock_movements',fk('operation_id','business_operations'),fk('stock_id','inventory'),col('delta',sa.Integer()),col('at',sa.Integer()),sa.UniqueConstraint('operation_id','stock_id'),sa.CheckConstraint('delta <> 0'))
    make('transport_providers',col('name',sa.String(120)),col('capacity',sa.Integer()),col('cost_paise',sa.BigInteger()),col('lead_days',sa.Integer()),sa.CheckConstraint('capacity > 0 AND cost_paise >= 0 AND lead_days >= 0'),sa.UniqueConstraint('org_id','name'))
    make('shipment_events',fk('shipment_id','shipments'),fk('operation_id','business_operations',unique=True),col('status',sa.String(40)),col('at',sa.Integer()))
    make('simulation_records',fk('order_id','orders'),col('scenario',sa.JSON()),col('result',sa.JSON()),col('created_at',sa.Integer()))
    make('agent_runs',fk('order_id','orders'),fk('user_id','users'),col('request',sa.Text()),col('locale',sa.String(12)),col('status',sa.String(40)),col('result',sa.JSON()),col('created_at',sa.Integer()))
def downgrade():
    for name in ('agent_runs','simulation_records','shipment_events','transport_providers','stock_movements','business_operations'):
        op.drop_index('ix_'+name+'_org_id',table_name=name)
        op.drop_table(name)
