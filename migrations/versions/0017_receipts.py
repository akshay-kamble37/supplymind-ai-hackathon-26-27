"""Recovery procurement receipt ledger."""
from alembic import op
import sqlalchemy as sa
revision="0017_receipts"
down_revision="0016_mcp_credentials"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('purchase_receipts',sa.Column('id',sa.String(36),primary_key=True),sa.Column('org_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False),sa.Column('purchase_id',sa.String(36),sa.ForeignKey('purchases.id'),nullable=False),sa.Column('stock_id',sa.String(36),sa.ForeignKey('inventory.id'),nullable=False),sa.Column('operation_id',sa.String(36),sa.ForeignKey('business_operations.id'),nullable=False,unique=True),sa.Column('quantity',sa.Integer(),nullable=False),sa.Column('created_at',sa.Integer(),nullable=False),sa.CheckConstraint('quantity > 0'))
    op.create_index('ix_purchase_receipts_org_id','purchase_receipts',['org_id'])
    if op.get_context().dialect.name=='postgresql':
        # purchases has no inbound tenant FK in 0014.
        op.create_unique_constraint('uq_purchases_tenant_id','purchases',['org_id','id'])
        for field,parent in [('purchase_id','purchases'),('stock_id','inventory'),('operation_id','business_operations')]:
            op.create_foreign_key('fk_receipt_'+field+'_tenant','purchase_receipts',parent,['org_id',field],['org_id','id'])
def downgrade():
    op.drop_index('ix_purchase_receipts_org_id',table_name='purchase_receipts')
    op.drop_table('purchase_receipts')
    if op.get_context().dialect.name=='postgresql':op.drop_constraint('uq_purchases_tenant_id','purchases',type_='unique')
