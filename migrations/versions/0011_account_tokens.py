"""Account email verification and password reset token storage."""
from alembic import op
import sqlalchemy as sa
revision="0011_account_tokens"
down_revision="0010_jobs"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column('users',sa.Column('email_verified_at',sa.Integer(),nullable=True))
    op.create_table('account_tokens',sa.Column('token_hash',sa.String(64),primary_key=True),sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id'),nullable=False),sa.Column('purpose',sa.String(30),nullable=False),sa.Column('expires',sa.Integer(),nullable=False),sa.Column('used_at',sa.Integer(),nullable=True))
    op.create_index('ix_account_tokens_user_id','account_tokens',['user_id'])
def downgrade():
    op.drop_index('ix_account_tokens_user_id',table_name='account_tokens')
    op.drop_table('account_tokens')
    with op.batch_alter_table('users') as batch: batch.drop_column('email_verified_at')
