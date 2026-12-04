"""Transactional domain events."""
from alembic import op
import sqlalchemy as sa
revision="0012_domain_events"
down_revision="0011_account_tokens"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('domain_events',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('org_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False),
        sa.Column('actor_id',sa.String(36),sa.ForeignKey('users.id'),nullable=False),
        sa.Column('event_type',sa.String(80),nullable=False),
        sa.Column('payload',sa.JSON(),nullable=False),
        sa.Column('status',sa.String(20),nullable=False),
        sa.Column('created_at',sa.Integer(),nullable=False),
        sa.Column('processed_at',sa.Integer(),nullable=True),
        sa.CheckConstraint("status IN ('PENDING','PROCESSED','SKIPPED')"))
    op.create_index('ix_domain_events_org_id','domain_events',['org_id'])
def downgrade():
    op.drop_index('ix_domain_events_org_id',table_name='domain_events')
    op.drop_table('domain_events')
