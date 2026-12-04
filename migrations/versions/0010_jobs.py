"""Durable organization-scoped workflow jobs."""
from alembic import op
import sqlalchemy as sa
revision="0010_jobs"
down_revision="0009_schedule"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('workflow_jobs',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('org_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False),
        sa.Column('order_id',sa.String(36),sa.ForeignKey('orders.id'),nullable=False),
        sa.Column('requested_by',sa.String(36),sa.ForeignKey('users.id'),nullable=False),
        sa.Column('workflow',sa.String(30),nullable=False),
        sa.Column('status',sa.String(30),nullable=False),
        sa.Column('snapshot_hash',sa.String(64),nullable=False),
        sa.Column('run_id',sa.String(36),sa.ForeignKey('agent_runs.id'),nullable=True),
        sa.Column('created_at',sa.Integer(),nullable=False),
        sa.Column('completed_at',sa.Integer(),nullable=True),
        sa.UniqueConstraint('org_id','order_id','workflow','snapshot_hash'))
    op.create_index('ix_workflow_jobs_org_id','workflow_jobs',['org_id'])
def downgrade():
    op.drop_index('ix_workflow_jobs_org_id',table_name='workflow_jobs')
    op.drop_table('workflow_jobs')
