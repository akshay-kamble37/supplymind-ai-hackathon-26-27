"""Customer master records and tenant-safe customer order references."""
from alembic import op
import sqlalchemy as sa
revision = "0004_customers"
down_revision = "0003_auth_limits"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('customers',
        sa.Column('name',sa.String(120),nullable=False),
        sa.Column('code',sa.String(60),nullable=False),
        sa.Column('active',sa.Boolean(),nullable=False),
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('org_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False),
        sa.UniqueConstraint('org_id','code'),
        sa.UniqueConstraint('org_id','id'))
    op.create_index('ix_customers_org_id','customers',['org_id'])
    with op.batch_alter_table('orders') as batch:
        batch.add_column(sa.Column('customer_id',sa.String(36),nullable=True))
        batch.create_foreign_key('fk_orders_customer_tenant','customers',['org_id','customer_id'],['org_id','id'])
        batch.create_index('ix_orders_customer_id',['customer_id'])

def downgrade():
    with op.batch_alter_table('orders') as batch:
        batch.drop_index('ix_orders_customer_id')
        batch.drop_constraint('fk_orders_customer_tenant',type_='foreignkey')
        batch.drop_column('customer_id')
    op.drop_index('ix_customers_org_id',table_name='customers')
    op.drop_table('customers')
