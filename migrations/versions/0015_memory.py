"""Private conversations and pgvector expression index."""
from alembic import op
import sqlalchemy as sa
revision="0015_memory"
down_revision="0014_tenant_refs"
branch_labels=None
depends_on=None
def fk(n,t):return sa.Column(n,sa.String(36),sa.ForeignKey(t+'.id'),nullable=False)
def make(n,*args):
    op.create_table(n,sa.Column('id',sa.String(36),primary_key=True),fk('org_id','organizations'),*args)
    op.create_index('ix_'+n+'_org_id',n,['org_id'])
def upgrade():
    make('conversations',fk('owner_id','users'),sa.Column('title',sa.String(120),nullable=False),sa.Column('created_at',sa.Integer(),nullable=False))
    make('conversation_turns',fk('conversation_id','conversations'),sa.Column('run_id',sa.String(36),sa.ForeignKey('agent_runs.id'),nullable=False,unique=True),sa.Column('sequence',sa.Integer(),nullable=False),sa.Column('created_at',sa.Integer(),nullable=False),sa.UniqueConstraint('conversation_id','sequence'))
    if op.get_context().dialect.name=='postgresql':
        op.create_unique_constraint('uq_conversations_tenant_id','conversations',['org_id','id'])
        op.create_foreign_key('fk_turns_conversation_tenant','conversation_turns','conversations',['org_id','conversation_id'],['org_id','id'])
        op.create_foreign_key('fk_turns_run_tenant','conversation_turns','agent_runs',['org_id','run_id'],['org_id','id'])
        op.execute("CREATE INDEX ix_knowledge_vector_hnsw ON knowledge_chunks USING hnsw ((CAST(CAST(embedding AS text) AS vector(768))) vector_cosine_ops) WHERE json_typeof(embedding)='array'")
def downgrade():
    if op.get_context().dialect.name=='postgresql':
        op.drop_index('ix_knowledge_vector_hnsw',table_name='knowledge_chunks')
    for n in ('conversation_turns','conversations'):
        op.drop_index('ix_'+n+'_org_id',table_name=n);op.drop_table(n)
