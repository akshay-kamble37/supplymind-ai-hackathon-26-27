"""Database-enforced same-organization references (PostgreSQL)."""
from alembic import op
revision="0014_tenant_refs"
down_revision="0013_analytics"
branch_labels=None
depends_on=None
LINKS={"inventory":{"product_id":"products","warehouse_id":"warehouses"},"offers":{"supplier_id":"suppliers","product_id":"products"},"orders":{"product_id":"products"},"disruptions":{"order_id":"orders"},"plans":{"order_id":"orders"},"purchases":{"plan_id":"plans","offer_id":"offers"},"reservations":{"plan_id":"plans","stock_id":"inventory"},"shipments":{"plan_id":"plans","order_id":"orders"},"stock_movements":{"operation_id":"business_operations","stock_id":"inventory"},"shipment_events":{"shipment_id":"shipments","operation_id":"business_operations"},"simulation_records":{"order_id":"orders"},"agent_runs":{"order_id":"orders"},"knowledge_chunks":{"document_id":"knowledge_documents"},"manual_reservations":{"stock_id":"inventory","order_id":"orders"},"quote_requests":{"supplier_id":"suppliers","product_id":"products"},"business_rules":{"product_id":"products"},"shipment_schedules":{"shipment_id":"shipments","provider_id":"transport_providers","operation_id":"business_operations"},"workflow_jobs":{"order_id":"orders","run_id":"agent_runs"},"supplier_performance":{"supplier_id":"suppliers"},"twin_snapshots":{"order_id":"orders"}}
PARENTS=sorted({parent for fields in LINKS.values() for parent in fields.values()})
def upgrade():
    if op.get_context().dialect.name!='postgresql':return
    # Validate existing data using non-destructive constraint creation.
    for parent in PARENTS:
        op.create_unique_constraint('uq_'+parent+'_tenant_id',parent,['org_id','id'])
    for child,fields in LINKS.items():
        for field,parent in fields.items():
            op.create_foreign_key('fk_'+child+'_'+field+'_tenant',child,parent,['org_id',field],['org_id','id'])
def downgrade():
    if op.get_context().dialect.name!='postgresql':return
    for child,fields in LINKS.items():
        for field,parent in fields.items():
            op.drop_constraint('fk_'+child+'_'+field+'_tenant',child,type_='foreignkey')
    for parent in PARENTS:
        op.drop_constraint('uq_'+parent+'_tenant_id',parent,type_='unique')
