"""Persist tenant sales observations and reliable integration outbox."""
from alembic import op
import sqlalchemy as sa

revision = "0018_sales_outbox"
down_revision = "0017_receipts"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "sales_observations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("org_id", sa.String(36), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("product_id", sa.String(36), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("warehouse_id", sa.String(36), sa.ForeignKey("warehouses.id"), nullable=False),
        sa.Column("period", sa.Integer(), nullable=False),
        sa.Column("units", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(40), nullable=False, server_default="manual"),
        sa.CheckConstraint("period >= 0 AND units >= 0"),
        sa.UniqueConstraint("org_id", "product_id", "warehouse_id", "period", name="uq_sales_observation_period"),
    )
    op.create_index("ix_sales_observations_org_id", "sales_observations", ["org_id"])
    op.create_index("ix_sales_observations_org_product_period", "sales_observations", ["org_id", "product_id", "period"])
    op.create_table(
        "integration_outbox",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("org_id", sa.String(36), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("destination", sa.String(30), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("idempotency_key", sa.String(100), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="PENDING"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("next_attempt_at", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error_type", sa.String(80), nullable=True),
        sa.Column("provider_reference", sa.String(120), nullable=True),
        sa.Column("created_at", sa.Integer(), nullable=False),
        sa.Column("delivered_at", sa.Integer(), nullable=True),
        sa.CheckConstraint("attempts >= 0"),
        sa.CheckConstraint("status IN ('PENDING','SENT','DELIVERED','FAILED','CANCELLED')"),
        sa.UniqueConstraint("org_id", "idempotency_key", name="uq_outbox_org_idempotency"),
    )
    op.create_index("ix_integration_outbox_org_id", "integration_outbox", ["org_id"])
    op.create_index("ix_outbox_dispatch", "integration_outbox", ["status", "next_attempt_at", "created_at"])
    op.create_table(
        "communication_consents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("org_id", sa.String(36), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("channel", sa.String(20), nullable=False),
        sa.Column("recipient_hash", sa.String(64), nullable=False),
        sa.Column("opted_in", sa.Boolean(), nullable=False),
        sa.Column("consent_source", sa.String(80), nullable=False),
        sa.Column("updated_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("updated_at", sa.Integer(), nullable=False),
        sa.CheckConstraint("channel IN ('sms','whatsapp')"),
        sa.UniqueConstraint("org_id", "channel", "recipient_hash", name="uq_communication_consent"),
    )
    op.create_index("ix_communication_consents_org_id", "communication_consents", ["org_id"])
    op.create_index("ix_communication_consent_lookup", "communication_consents", ["org_id", "channel", "recipient_hash"])


def downgrade():
    op.drop_index("ix_communication_consent_lookup", table_name="communication_consents")
    op.drop_index("ix_communication_consents_org_id", table_name="communication_consents")
    op.drop_table("communication_consents")
    op.drop_index("ix_outbox_dispatch", table_name="integration_outbox")
    op.drop_index("ix_integration_outbox_org_id", table_name="integration_outbox")
    op.drop_table("integration_outbox")
    op.drop_index("ix_sales_observations_org_product_period", table_name="sales_observations")
    op.drop_index("ix_sales_observations_org_id", table_name="sales_observations")
    op.drop_table("sales_observations")
