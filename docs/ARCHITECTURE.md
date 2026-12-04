# SupplyMind AI — Architecture and operating guide

## Deployed application boundary

```mermaid
flowchart LR
 Browser --> Next[Next.js workspace]
 Browser --> Static[Render workspace]
 Next --> API[FastAPI]
 Static --> API
 API --> Auth[Session and organization role checks]
 Auth --> Service[Business services]
 Service --> DB[(Neon PostgreSQL)]
 Service --> Event[Domain event and workflow job]
 Event --> Worker[Optional scoped worker]
 Worker --> Graph[LangGraph supervisor and specialist nodes]
 Graph --> Tools[Validated read-only tools]
 Tools --> DB
 Tools --> Solver[CP-SAT and scenario engines]
 Graph --> Knowledge[Organization knowledge evidence]
 Service --> Approval[Separate human approval]
 Approval --> Execute[Revalidation and internal execution]
 Execute --> DB
 API --> MCP[Optional read-only MCP transport]
```

## Core data relationships

```mermaid
erDiagram
 ORGANIZATIONS ||--o{ MEMBERSHIPS : contains
 USERS ||--o{ MEMBERSHIPS : belongs
 ORGANIZATIONS ||--o{ PRODUCTS : owns
 ORGANIZATIONS ||--o{ WAREHOUSES : owns
 PRODUCTS ||--o{ INVENTORY : stocked
 WAREHOUSES ||--o{ INVENTORY : holds
 SUPPLIERS ||--o{ OFFERS : quotes
 PRODUCTS ||--o{ OFFERS : quoted
 CUSTOMERS ||--o{ ORDERS : places
 PRODUCTS ||--o{ ORDERS : requested
 ORDERS ||--o{ PLANS : evaluated
 PLANS ||--o{ PURCHASES : records
 PLANS ||--o{ RESERVATIONS : records
 PLANS ||--o{ SHIPMENTS : records
 PURCHASES ||--o{ PURCHASE_RECEIPTS : reconciled
 ORDERS ||--o{ AGENT_RUNS : analyzed
 ORDERS ||--o{ WORKFLOW_JOBS : queued
 ORGANIZATIONS ||--o{ BUSINESS_OPERATIONS : governs
 ORGANIZATIONS ||--o{ DOMAIN_EVENTS : publishes
 KNOWLEDGE_DOCUMENTS ||--o{ KNOWLEDGE_CHUNKS : indexed
```

The diagram shows core relationships, not every table. Alembic migrations are the authoritative schema. PostgreSQL has composite tenant foreign keys; API access checks remain mandatory.

## Approval workflow

```mermaid
flowchart TD
 A[Record business inputs] --> B[Run evidence analysis]
 B --> C[Create recovery proposal]
 C --> D{Feasible}
 D -->|No| E[Review constraints]
 D -->|Yes| F[Await separate approver]
 F --> G{Decision}
 G -->|Reject| H[Rejected]
 G -->|Approve| I[Revalidate snapshot, expiry and approver authority]
 I --> J{Still valid}
 J -->|No| K[Stale or expired]
 J -->|Yes| L[Atomic internal execution]
 L --> M[Compare persisted evidence]
 M --> N[Record verification and notify]
```

## Operating controls

Create and edit products, warehouses, suppliers and customers before recording stock, quotations and orders. Use the Overview metrics to identify open work. Planning supports deterministic evidence workflows and optional local-model routing. The separate integrated-planning tool compares procurement and configured transportation candidates; those candidates are analytical and not directly executable through existing recovery approval.

Use Settings for staff access, business policies, scoped credentials and audit. Never expose passwords, database URLs or bearer tokens. In-app notifications are supported; real SMTP delivery requires an eligible authorized configuration. Use non-sensitive records until security review is complete.

### Runtime dependencies and failure handling

- PostgreSQL and pgvector: hosted database; apply migrations through a controlled release, verify revision and readiness, back up before schema changes.
- Local inference: optional loopback-only model service. A model must actually be installed, started and verified; fallback routing is deterministic.
- Worker: standalone opt-in worker or co-located PostgreSQL web worker. A free web service may sleep and therefore cannot guarantee uninterrupted processing. Jobs persist between restarts.
- MCP: optional scoped read-only transport. See MCP.md. No public write tool exposure.
- SMTP: optional credentialed SSL service; keep disabled until delivery and verification are tested.
- Security: production startup guard remains. The Google Safe Browsing warning must be independently investigated and resolved before distributing the flagged URL.

### Release and rollback

Verify the GitHub commit, CI jobs, Render health, Vercel deployment and asset version. Run browser checks on disposable data. Roll back to a known compatible application commit only when its expected schema revision matches the database; prefer a forward correction for additive schema changes. Do not run a destructive database downgrade against live records. Use provider-managed backup/restore procedures and test restoration in an authorized isolated environment. Never report a provider connection, security clearance or final release without direct evidence.

See TOOL_AUDIT.md for mandatory tool coverage and current semantic limitations, PROGRESS.md for implementation evidence, and original-requirements.md for the original scope.
