"""Persistent in-app notifications."""
from alembic import op
import sqlalchemy as sa
revision="0007_notifications"
down_revision="0006_knowledge"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('notifications',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('org_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False),
        sa.Column('recipient_id',sa.String(36),sa.ForeignKey('users.id'),nullable=False),
        sa.Column('sender_id',sa.String(36),sa.ForeignKey('users.id'),nullable=True),
        sa.Column('kind',sa.String(40),nullable=False),
        sa.Column('title',sa.String(160),nullable=False),
        sa.Column('message',sa.Text(),nullable=False),
        sa.Column('reference_id',sa.String(36),nullable=True),
        sa.Column('request_key',sa.String(100),nullable=False),
        sa.Column('created_at',sa.Integer(),nullable=False),
        sa.Column('read_at',sa.Integer(),nullable=True),
        sa.UniqueConstraint('org_id','recipient_id','request_key'))
    op.create_index('ix_notifications_org_id','notifications',['org_id'])
    op.create_index('ix_notifications_recipient_id','notifications',['recipient_id'])
def downgrade():
    op.drop_index('ix_notifications_recipient_id',table_name='notifications')
    op.drop_index('ix_notifications_org_id',table_name='notifications')
    op.drop_table('notifications')
