"""Enable vector search capability for PostgreSQL deployments."""
from alembic import op
revision = "0002_vector"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    if op.get_context().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

def downgrade():
    # Leave shared extension installed; other schemas may depend on it.
    pass
