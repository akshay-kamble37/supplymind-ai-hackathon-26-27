# SupplyMind AI — Workspace user and administrator guide

Use an isolated demonstration organization and non-sensitive data until the production gate has been cleared. The application does not send purchase orders to suppliers, book carriers or transfer money.

## Get started

1. Register or sign in using your email and password. Complete email verification if required by the deployment.
2. Create an isolated organization or redeem an invitation issued by its administrator.
3. Select the correct organization before opening any business records.
4. Set the preferred interface language. Untranslated labels and evidence may still appear in English.

## Role-based workflows

| Role | Typical responsibilities |
|---|---|
| Administrator | Organization setup, invitations, policies, diagnostics and permitted approvals |
| Manager | Business oversight, planning and team coordination |
| Procurement | Supplier quotations, recovery planning and procurement requests |
| Warehouse | Stock records, inventory reservations and receipts |
| Logistics | Transport records, shipment planning and tracking |
| Finance | Budget review and separate approval of permitted proposals |
| Auditor | Review authorized audit records and operational evidence |

The server enforces authorization; a visible control does not itself confer permission.

## Daily business operations

Create products and warehouses before entering inventory. Create suppliers and quotations before comparing procurement options. Create customers before recording orders. Enter transport providers before integrated planning. Use the overview to find outstanding orders and disruptions.

## Planning and AI

Open the planning assistant, select an order and submit a question or choose a workflow. Examine the resulting tool evidence, selection mode and delegation decisions. A trace ID identifies the recorded tool invocation. Optional model routing does not authorize transactions. Review the actual quantities, deadlines, budget and solver status.

Create a recovery proposal when appropriate. A different authorized approver must review the proposal. Approval does not guarantee execution: the server checks expiry, current records and permissions again. Inspect resulting reservations, purchases and shipment records after successful internal execution. If the proposal becomes stale, generate a fresh proposal instead of bypassing validation.

## Notifications and troubleshooting

Review notifications and mark them read when appropriate. Manual messages are retained as entered. If a request fails, note its request ID and the affected operation. For a timed-out write, inspect the relevant records before retrying; the server may have committed it. An expired session requires sign-in again. Do not create duplicate accounts when a database connection fails.

## Administrator operations

Invite users only into their intended organization and grant the minimum role. Maintain separate proposer and approver accounts. Review the system-status page for pool usage, worker heartbeat, pending events and provider configuration. A configured provider is not necessarily reachable. Revoke unused credentials, review audit history, and follow the operations runbook for backup and deployment changes.

## Limits

Google OAuth, complete translation coverage and public production activation remain release work. Hosted integrations require authorized configuration. Free hosting cannot guarantee continuous background execution.
