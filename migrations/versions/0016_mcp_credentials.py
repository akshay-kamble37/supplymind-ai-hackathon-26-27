"""Short-lived scoped MCP credentials."""
from alembic import op
import sqlalchemy as sa
revision="0016_mcp_credentials"
down_revision="0015_memory"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('mcp_credentials',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('org_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False),
        sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id'),nullable=False),
        sa.Column('token_hash',sa.String(64),nullable=False,unique=True),
        sa.Column('name',sa.String(120),nullable=False),
        sa.Column('expires',sa.Integer(),nullable=False),
        sa.Column('revoked_at',sa.Integer(),nullable=True),
        sa.Column('created_at',sa.Integer(),nullable=False))
    op.create_index('ix_mcp_credentials_org_id','mcp_credentials',['org_id'])
def downgrade():
    op.drop_index('ix_mcp_credentials_org_id',table_name='mcp_credentials')
    op.drop_table('mcp_credentials')
