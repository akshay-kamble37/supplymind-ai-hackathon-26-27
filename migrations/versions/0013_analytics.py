"""Recorded route matrices, supplier evidence and versioned twins."""
from alembic import op
import sqlalchemy as sa
revision="0013_analytics"
down_revision="0012_domain_events"
branch_labels=None
depends_on=None
def col(n,t):return sa.Column(n,t,nullable=False)
def fk(n,t):return sa.Column(n,sa.String(36),sa.ForeignKey(t+'.id'),nullable=False)
def make(n,*args):
    op.create_table(n,sa.Column('id',sa.String(36),primary_key=True),fk('org_id','organizations'),*args)
    op.create_index('ix_'+n+'_org_id',n,['org_id'])
def upgrade():
    make('route_matrices',col('name',sa.String(120)),col('matrix',sa.JSON()),fk('creator_id','users'),col('created_at',sa.Integer()))
    make('supplier_performance',fk('supplier_id','suppliers'),col('promised_day',sa.Integer()),col('received_day',sa.Integer()),col('ordered_units',sa.Integer()),col('accepted_units',sa.Integer()),col('reference',sa.String(100)),sa.UniqueConstraint('org_id','supplier_id','reference'),sa.CheckConstraint('promised_day >= 0 AND received_day >= 0 AND ordered_units > 0 AND accepted_units >= 0 AND accepted_units <= ordered_units'))
    make('twin_snapshots',fk('order_id','orders'),col('snapshot_hash',sa.String(64)),col('graph',sa.JSON()),col('source',sa.JSON()),col('created_at',sa.Integer()),sa.UniqueConstraint('org_id','order_id','snapshot_hash'))
def downgrade():
    for n in ('twin_snapshots','supplier_performance','route_matrices'):
        op.drop_index('ix_'+n+'_org_id',table_name=n);op.drop_table(n)
