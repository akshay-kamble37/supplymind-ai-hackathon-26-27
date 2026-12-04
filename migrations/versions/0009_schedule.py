"""Approved internal shipment schedule history."""
from alembic import op
import sqlalchemy as sa
revision="0009_schedule"
down_revision="0008_lifecycle"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('shipment_schedules',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('org_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False),
        sa.Column('shipment_id',sa.String(36),sa.ForeignKey('shipments.id'),nullable=False),
        sa.Column('provider_id',sa.String(36),sa.ForeignKey('transport_providers.id'),nullable=False),
        sa.Column('operation_id',sa.String(36),sa.ForeignKey('business_operations.id'),nullable=False,unique=True),
        sa.Column('ready_days',sa.Integer(),nullable=False),
        sa.Column('arrival_days',sa.Integer(),nullable=False),
        sa.Column('cost_paise',sa.BigInteger(),nullable=False),
        sa.Column('created_at',sa.Integer(),nullable=False),
        sa.CheckConstraint('ready_days >= 0 AND arrival_days >= ready_days AND cost_paise >= 0'))
    op.create_index('ix_shipment_schedules_org_id','shipment_schedules',['org_id'])
def downgrade():
    op.drop_index('ix_shipment_schedules_org_id',table_name='shipment_schedules')
    op.drop_table('shipment_schedules')
