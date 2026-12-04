"""Organization-scoped knowledge documents and chunks."""
from alembic import op
import sqlalchemy as sa
revision="0006_knowledge"
down_revision="0005_operations"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('knowledge_documents',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('org_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False),
        sa.Column('title',sa.String(200),nullable=False),
        sa.Column('content_hash',sa.String(64),nullable=False),
        sa.Column('created_by',sa.String(36),sa.ForeignKey('users.id'),nullable=False),
        sa.Column('created_at',sa.Integer(),nullable=False),
        sa.UniqueConstraint('org_id','content_hash'))
    op.create_index('ix_knowledge_documents_org_id','knowledge_documents',['org_id'])
    op.create_table('knowledge_chunks',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('org_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False),
        sa.Column('document_id',sa.String(36),sa.ForeignKey('knowledge_documents.id'),nullable=False),
        sa.Column('sequence',sa.Integer(),nullable=False),
        sa.Column('content',sa.Text(),nullable=False),
        sa.Column('embedding',sa.JSON(),nullable=True),
        sa.Column('embedding_model',sa.String(120),nullable=True),
        sa.UniqueConstraint('document_id','sequence'))
    op.create_index('ix_knowledge_chunks_org_id','knowledge_chunks',['org_id'])
def downgrade():
    for name in ('knowledge_chunks','knowledge_documents'):
        op.drop_index('ix_'+name+'_org_id',table_name=name)
        op.drop_table(name)
