"""Persistent authentication rate limits."""
from alembic import op
import sqlalchemy as sa
revision = "0003_auth_limits"
down_revision = "0002_vector"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('auth_rate_limits',
        sa.Column('key', sa.String(64), primary_key=True),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('expires', sa.Integer(), nullable=False),
        sa.CheckConstraint('attempts > 0'))
    op.create_index('ix_auth_rate_limits_expires', 'auth_rate_limits', ['expires'])

def downgrade():
    op.drop_index('ix_auth_rate_limits_expires', table_name='auth_rate_limits')
    op.drop_table('auth_rate_limits')
