# Implementation progress — local pilot v0.1.0

## Current implementation and release status — 2026-12-28

| Area | Current status | Evidence / remaining work |
|---|---|---|
| Architecture and scope | Implemented for pilot | Next.js 16 frontend, FastAPI backend, tenant-scoped operations, agent workflows and integration adapters documented. Digital Twin and standalone What-if Simulation are not promoted product features. |
| Database and migrations | CI verified | SQLite and PostgreSQL 16 migration upgrade/downgrade/upgrade checks pass in GitHub Actions. Live Neon production configuration and data migration are not independently verified. |
| Identity and access | Code implemented; live IdP pending | Local auth, password hashing, tenant RBAC, Google OIDC with PKCE/state/nonce and identity linking are in code. Google client values exist as Render key names, but values are not inspected and `ENABLE_GOOGLE_OIDC` is not present in the service's direct environment key list. |
| Business operations | Broad pilot implementation | Products, warehouses, suppliers, stock, orders, procurement, receipts, shipments, approvals, audit and related records are implemented. Some integrations remain intentionally internal/demo-only. |
| Business tools | Acceptance suite passing | Mandatory tool names, typed read-tool output contracts and governed action routes are present. The full CI suite passes; action lifecycle and domain edge-case coverage still needs continued expansion. |
| Agent orchestration | Checkpoint/resume CI verified | Manager plus eight specialist roles, native LangGraph checkpoint persistence, tenant/requester revalidation, snapshot staleness protection and bounded retries. SQLite, PostgreSQL and Windows regression suites pass on the latest green run. |
| Forecasting and optimization | Implemented with bounded scope | Persisted sales observations, inventory policy and forecasting tools, OR-Tools-based planning and constraint checks are present. Provider/data quality and real customer-scale benchmarking remain. |
| Disruptions and approvals | Implemented with governance | Disruption analysis, approval workflows, audit trail and idempotent internal actions exist. External purchases/payments/carrier bookings remain disabled. |
| Knowledge and integrations | Code implemented; provider setup pending | RAG/knowledge and MCP paths exist. Resend, Twilio, n8n, Sarvam, Exotel and Langfuse adapters are implemented but must not be described as live until their provider credentials and callbacks are verified. |
| Localization | Partial implementation | 23 locale codes, RTL handling, Sarvam full-coverage translation API and consent-based dynamic translation of primary navigation/common UI labels and descriptions. Some page-specific copy and native-speaker review remain. |
| Frontend and UX | CI verified | Next.js production build and browser smoke tests pass, including the mobile navigation viewport regression check. Native-speaker visual review and broader device/browser coverage remain. |
| Security | Automated CI checks passing; independent review pending | Dependency audit passes. Production startup guard remains active; identity hardening, rate-limit review, threat modeling and independent security sign-off are release blockers. |
| Deployment | Render pilot deployment live | Render reports the latest `main` commit deployed and application startup complete. Vercel commit status reports a build-rate-limit failure and the connected Vercel project search returned no matching project. No production release is approved. |

## Latest verification evidence

- GitHub Actions workflow run **52210851109** completed with conclusion **success** on 2026-12-28 for commit `bfd16503731b8a5e5a2a80edaf183da2085ae113`.
- Passing jobs: SQLite, PostgreSQL 16, Windows local regression, browser smoke, frontend production build and dependency security.
- The first run exposed a real agent graph compilation defect (`CompiledStateGraph` was compiled twice); this was fixed by injecting the checkpointer into `build_agent_team` before compilation. The next green run verified checkpointed execution on SQLite and PostgreSQL.
- The browser suite exposed a mobile navigation width defect; the navigation container CSS was constrained to the viewport while retaining horizontal tab scrolling. The latest run passed the browser suite.
- Render service `supplymind-ai-hackathon-26-27` reports the latest commit live and logs show application startup complete and HTTP 200 health/root probes.
- The combined GitHub commit status still reports Vercel failure with a build-rate-limit target. The connected Vercel project lookup returned no matching project, so Vercel deployment is not verified.
- No external provider credentials were read or exposed. Render's direct environment-variable name listing (which excludes linked environment groups) does not show the enablement/configuration keys for Google OIDC, Resend operations, Twilio, n8n, Sarvam or Exotel. Langfuse key names exist, but its enablement flag is absent from that direct list. Resend API key name exists, but sender and webhook-secret names are absent.
- Production remains disabled by the explicit startup guard in `app/main.py`. Do not remove that guard until identity verification, rate limiting, production PostgreSQL tests and independent security review are signed off.

## Release gates still open

1. Configure and verify Google OAuth, Resend sender/webhook, Twilio, n8n, Sarvam, Exotel and Langfuse credentials/callbacks in provider secret stores. Do not paste secrets into GitHub or chat.
2. Resolve the Vercel build-rate-limit/project-access issue, or explicitly choose Render as the sole pilot deployment target.
3. Verify live health/readiness, database connectivity, migration state, backups, TLS, callback reachability, alerting and rollback procedures.
4. Complete independent security review and verify production identity/rate-limit controls before changing the production startup guard.
5. Conduct native-speaker review of all 23 locales and broader responsive/accessibility QA.

**Status:** automated acceptance and regression checks are complete and green for the recorded commit. External provider configuration, Vercel deployment verification and production release sign-off are not complete. This project is not marked production-ready.

## M02 continuation — 2026-12-04

- Repository is initialized on main; initial CI run 47266104345 passed 11 tests.
- Dedicated Neon creation attempted under the connected free organization; rejected because Vercel manages the organization. No Neon resources were created. Provision via the Vercel Marketplace or a separately authorized free Neon organization.
- Added PostgreSQL 16 + pgvector disposable CI service, upgrade/downgrade/upgrade checks and full workflow suite against both SQLite and PostgreSQL. Test URL restricted to a local dedicated database; no live database credentials needed. Added database constraint and vector operation tests.
- CI results for this change are pending until independently checked. Production remains disabled; no public deployment, live AI or external transactions enabled.

## M03 continuation — auth request controls

Added persistent fixed-window registration/login throttling with an independent committed transaction (failed passwords cannot roll back counters), atomic PostgreSQL/SQLite upsert and a test for cross-session persistence and ignoring untrusted forwarded headers. Limits are per ASGI peer address, not per account; trusted reverse-proxy configuration, account-level controls, scheduled expiry cleanup, email ownership verification and password recovery remain release gates. CI verification pending. Production startup guard unchanged.

## M02 hosted Neon initialization — 2026-12-04

- User-provisioned dedicated Neon project `supplumind-ai`, project ID `raspy-grass-35826832`, default `main` branch, database `neondb`, PostgreSQL 18.7. Connector query succeeded; original public schema empty.
- Initialized using SQL translated from the verified migration definitions 0001_initial, 0002_vector and 0003_auth_limits in one guarded transaction through the Neon connector (not an Alembic CLI invocation). Stamped alembic_version only within the successful schema transaction. Verified 18 application tables plus version table, 32 foreign keys, 5 check constraints, 9 unique constraints, vector extension 0.8.7 and vector distance test returning 0. No user or organization data inserted.
- CI run 47267129657 completed successfully on SQLite and PostgreSQL. The database URL was not committed. Hosted application connectivity via a deployed runtime, email verification, password reset and public deployment remain unverified; production guard unchanged. Rotate any credentials disclosed outside secret configuration before deployment.

## M04 customer workflow and hosted demo hardening
- Render free Docker service verified live at the dedicated URL on main (previous commit 24b13f8). Existing service is not a production-certified release.
- Added customer master records, creation/update/activation UI and API, unique tenant codes, tenant-aware composite FK for customer orders, and a customer-linked laptop seed. Legacy customer-name orders remain supported; existing records are not deleted.
- Hosted demo sessions now require Secure cookies, hosted readiness rejects SQLite or an outdated migration revision, and the home route supports HEAD. Production guard retained. Migration 0004 and both DB test suites require CI verification. Email verification/recovery and complete agentic functionality remain pending.

## Implementation-first batch M04.2–M04.5
Added operational records, transfer and receipt approvals, internal procurement commitments, transport providers, shipment status history, manual shortage detection and UI. All action records are organization scoped, with separate approvals and stale previews. Procurement draft is an internal operation record, not a complete purchase-order lifecycle. Comprehensive tests deferred at user request; no claim of verification. Migration 0005 is additive. Simulation and agent-run tables are foundations for follow-on features.

## Implementation-first M05–M10 batch
21 registered read-only tools, Gemini opt-in selection, LangGraph supervisor and eight specialist worker nodes, persisted agent-run traces, isolated SimPy scenarios and a NetworkX order graph with basic UI. Not nine independent LLM agents, full checkpoint/resume, 50 tools, validated regional language support, or full digital twin. Final integration testing deferred. Live model disabled by default; no real financial commitments. Dependencies and runtime deployment not verified.

## Implementation-first optimization and knowledge
Added an opt-in OR-Tools CP-SAT solver for the existing single-SKU contract; linear solver remains default. Added tenant-scoped text knowledge ingestion, duplicate detection, lexical search and optional Gemini embeddings with PostgreSQL pgvector distance retrieval. Text-only ingestion and unindexed vector search are current limits; no agent-grounded RAG or document lifecycle completion claimed. Migration 0006 is additive. Final tests and live provider configuration remain outstanding.

## Credential-independent workflow batch
28 read-only registered tools (7 added: root cause, warehouse allocation, transport costs, supplier outage, demand surge, scenario metrics, candidate ranking). Seven explicit deterministic LangGraph templates; user context recorded but not interpreted by a model. Recovery runs can create one approval proposal after fresh snapshot and creator/role checks; all existing approval and execution safeguards remain. External model call removed from copilot route, no paid calls. Source implementation only; comprehensive tests deferred. No claim of all 50 tools or fully autonomous LLM operation.

## Governed action gateway and local MCP bridge
Added ten typed explicitly invoked tools using existing business service functions: recovery proposal/execute/verify, approved transfers, receipts, internal procurement drafts and commitments, shipment transitions, stored simulation and incident creation. This is 28 read-only registry entries plus 10 separately registered action-gateway entries (38 callable entries total, not 38 of the original mandatory 50: some extra tools and partial internal-only implementations). Added UI and a FastMCP stdio bridge that exposes only authenticated read-only analysis and knowledge search, no hosted MCP service. Deterministic recovery now locks the organization during snapshot and retrieves local lexical document evidence. No external model access needed; comprehensive integration tests and deployment confirmation deferred.

## In-app notification workflow
Added persisted recipient-scoped notifications, team member selection for admin/manager, mark-as-read, idempotent request keys, automatic approval-request and decision notifications for recovery plans and operational requests. Added send_notification action gateway entry (in-app delivery only). Migration 0007 is additive; no hosted database schema or deployment claimed verified. 28 read-only tools + 11 action gateway entries = 39 registered callable entries with scope limitations; exact 50 mandatory tools not complete. Full testing deferred.

## Lifecycle implementation
Added manual reservation/release ledger, internal quotation request records, cancellation of unexecuted purchase drafts, product-specific reorder and penalty rules, typed action registrations and UI. Manual reservations must be released before recovery planning to avoid double allocation. No real supplier dispatch or financial transaction. Migration 0008 additive; runtime not yet verified.

## Calculation and evidence tools
Added configured reorder level, penalty scenario, comparable simulation savings, supplier purchase history/risk evidence, integrated single-shipment procurement/transport candidate and isolated recovery simulation. Historical delivery metrics remain unavailable rather than fabricated. Integrated candidate is not automatically executed. 34 read-only plus 15 governed action entries (49 callable entries including extra and partial tools). Full original scope not claimed; route optimization, shipment creation/rescheduling and broader historical supplier metrics need further work. Comprehensive tests deferred.

## Logistics and tool-name coverage
Added persisted approved internal schedule requests, carrier capacity/deadline validation, schedule history, idempotent retrieval of shipments created by verified recovery execution, and configured single-leg carrier choice. These are demo-only, not live carrier integration or geographic multi-stop route optimization. 35 read-only and 18 action entries (53 total). Original 50 names are represented, but several have narrower semantics, and source implementation is not final verified release. Migration 0009 additive.

## Durable workflow queue and fictional dataset
Added additive migration 0010, shortage-driven durable queue with snapshot deduplication, explicitly processed read-only jobs, and deterministic fictional dataset generation (20 products, 4 warehouses, 12 suppliers, 15 customers, 80 stocks, 240 offers, 20 rules, 120 orders, 5 carriers plus computed incidents). This is not a continuous worker or the entire specified dataset; no auto execution or real supplier data. UI exposes both features. Tests/deployment not verified.

## Next.js workspace source
Added separate React/TypeScript Next.js frontend with same-origin API rewrite, core auth/organization and role-aware business views, recovery, workflow queue, tool gateway, notification and knowledge interfaces. Existing Render frontend retained. 23 locale choices; partial English/Hindi/Marathi translations and explicit English fallback for remaining languages. Not a full 23-language UI, 50 separate pages or verified Vercel release. Dependencies and build not yet validated. Existing Vercel project detected as FastAPI; no project settings changed.

## Account recovery and frontend build
Added optional SMTP SSL email verification/reset, expiring hashed single-use tokens, session revocation, request throttles, Render workspace forms, and frontend CI build. Email delivery is disabled until securely configured; demo login does not require verified email. Production guard remains. Migration 0011 adds token storage and a nullable verification column. No credentials or email sent in this session. Final tests remain outstanding.

## Phase A management expansion
Added scoped profile/password/session controls, master-record updates, membership role changes/removal, budget editing, paginated/filterable record API, reports and centralized approval reads. Tightened creation role checks. Source changes only; integration verification remains pending. SMTP and production guard unchanged.

## Phase A durable execution
Added transactional audit-derived domain events, checkpointed one-tool-at-a-time LangGraph job processing with durable result state and bounded retries, requester membership revalidation, explicit event dispatch endpoint, and opt-in standalone PostgreSQL worker with expiry cleanup. Worker only performs read-only analysis, never financial actions; no worker deployed. Checkpoints are application-managed, not native LangGraph checkpointer. Migration 0012 requires deployment reconciliation; no comprehensive testing claimed.

## Phase A optimization and analytical evidence
Added recorded supplier performance observations, exact small-instance multi-stop route calculation from a configured matrix, joint multi-order CP-SAT allocation with shared stock/offer/budget constraints and independent feasibility checks, versioned twin snapshots, warehouse unavailability and modeled transport delay scenarios. Migration 0013 additive. These remain analytical candidates, not actual carrier dispatch or integrated multi-order execution. Source only; no comprehensive tests claimed.

## Phase A PostgreSQL tenant integrity
Migration 0014 adds 12 named unique tenant identifiers and 32 same-organization composite foreign keys for core business records, workflow jobs and knowledge. PostgreSQL constraints validate existing data; SQLite retains API isolation and existing constraints. This is not row-level security, and the hosted migration is not yet applied. Production guard remains.

## Phase A Next.js business interfaces
Added account/profile/reset/verification views, master editing, member management, operational approvals, reservations, quote requests, supplier metrics, route matrices, reports/export, read-only tool console, twin network and scenario forms, record search/pagination and five public information pages. Some workflows still need richer structured forms, API pagination wiring and full localization. No live browser verification claimed.

## Phase A local model and governed knowledge
Added optional loopback-only model adapter for local tool selection and 768-dimension embeddings; no external model service required for default routing. Added transparent keyword auto selection with fallback, PDF ingestion with bounded extraction, hybrid reciprocal rank retrieval, PostgreSQL vector expression index and private persistent conversation threads linked to audit runs. Local model must be installed and configured separately; no inference verified. History is stored, not automatically interpreted by the model. Migration 0015 pending. No paid calls or external provider enabled.

## Phase A MCP scope and governance diagnostics
Added short-lived revocable hashed MCP credentials tied to one member and organization, scoped read-only API routes, FastMCP registry resource, and no cookie sharing. Added request IDs and duration logs without request payloads, and synchronization of linked agent-run approval/execution state. Migration 0016 additive; hosted MCP transport remains local stdio only and must be verified. No automatic financial execution or credentials generated in this session.

## Phase A receipt-to-delivery reconciliation
Added separately approved recovery purchase receipts, stock and reservation reconciliation, prevention of excess receipt quantities, shipment dispatch/delivery validation, delivery-time stock consumption and order/disruption status updates. Historical recovery evidence is retained; no real external purchases or payments. Migration 0017 pending; existing delivered records are not rewritten. Scope is recovery-generated purchases, not all standalone procurement commitments. Integration tests remain pending.

## Phase A localization and workspace completion work
Expanded core auth/navigation/loading label catalogs to 19 locales (English plus 18 regional), with explicit fallback for Bodo, Kashmiri, Manipuri and Santali and untranslated feature labels. Draft translations require native-speaker evaluation; no full locale coverage claim. Added scoped MCP credential and conversation UI, schedule decision controls, locale-aware number display, private agent history access, and organization locking before membership authorization on mutations. Full multilingual responses and complete translated business UI remain pending.

## Workspace UX redesign
Grouped both Render and Next.js navigation into eight business areas with contextual subnavigation. Technical consoles moved under Settings and restricted in normal navigation to administrators; server-side permissions remain authoritative. Replaced database-table dashboard with six operational KPIs, open-order review and actionable organization setup. Removed seed actions and artificial default budget from normal user interfaces; both fixture endpoints are disabled in hosted mode and retained for local testing. Updated public copy and account setup, responsive layout, simplified tables and collapsed raw technical details. Existing data and approval protections retained. This is not a production certification: external financial actions remain disabled, secure email and other release gates remain pending, and the Google Safe Browsing warning requires investigation and review. No new migration required.

Corrected the frontend credential-display JSX parse error found in CI #27, cleared old organization data on organization changes, and retained a concise security limitation notice. Build revalidation pending.

## Workspace 0.3.1 frontend hardening
Added content-hashed static assets, explicit no-cache HTML/assets, frontend build identifier, guarded page navigation and clearer validation/error messages, warehouse directory with actual inventory balances and add/edit forms, empty-selection protection, currency input conversions, and more accessible loading/empty states. No new schema or hosted data changes. Vercel public alias previously served pre-redesign commit; production alias update requires a validated build. Browser smoke coverage is tracked separately; no assertion of all pages being defect-free.

Added CI Chromium regression coverage for both local Render-style and Next.js interfaces, using fresh disposable SQLite data: registration, organization creation, eight navigation groups, warehouse create/edit, product/stock records, every exposed contextual page and mobile overflow. Tests run independently of hosted credentials. Preserved entered form values during asynchronous loading; no live user data touched. Browser CI outcome pending.

## Phase A frontend follow-through
Explicit accessible field labels on both interfaces; omitted optional blank values from static form payloads; named product/warehouse stock columns and inventory selection labels; connected budget and account controls. Addresses the failing product-select locator; browser rerun required to establish the fix.

## Phase A procurement reconciliation and governance
Standalone internal procurement commitments now expose outstanding, partial and received quantities derived from durable approved receipt operations. Receipt execution validates product identity, outstanding units and stock limits, persists stock movements and remains idempotent. Receipt tool supports all approved receipt kinds. Existing operation approvals expire after 24 hours and execution rechecks the separate approver's membership; recovery plan rejection and verification update linked agent state. Both frontends expose receipt requests and purchase balances. No migration or external supplier dispatch. Shipment-schedule expiry and other lifecycle gaps remain.

Added approval freshness checks for shipment schedules and backend regression tests for standalone partial receipts, over-receipt prevention, replay and revoked approver permissions. The first accessible-label CI run passed the product selection and stock save, then failed on a duplicated quantity assertion; revised to target the product row. Each backend fixture uses a distinct disposable test peer to avoid accidental registration-throttle collisions.

## Phase A authentication abuse controls
Added bounded ASGI request bodies (including streamed input), account-level login/reset rate limits alongside peer limits, optional verified-email enforcement with SMTP startup configuration checks, password-change/reset revocation of scoped MCP tokens, and restricted browser capability headers. Production guard remains intact; SMTP and safe-browsing review still require external configuration. Added account-limit and request-size regressions; CI pending.

## Phase A native MCP transport
Implemented optional native stateless Streamable HTTP with the Python MCP SDK, one lifespan-managed transport instance, scoped bearer checks on every request and tool invocation, host allowlist, browser-origin rejection, bounded requests, per-peer and per-token throttles, registry resource and all registered read-only tools. Existing Render service can host it without a separate instance. Disabled by default pending protocol integration tests and hosting security review; no claim of live MCP deployment.

## Phase A integrated planning
Added bounded per-carrier integer optimization with per-request minimum order quantities, cost/time/risk objectives, independently checked quantities, capacity, deadline and combined budget, ranked carrier-specific alternatives and mandatory tool integration. Risk is an explicit proxy from recorded late/quality observations, not a forecast. Analysis-only candidates are not auto-executed or persisted as approved plans. Added disposable integrated-planning and native MCP protocol regressions; tests pending.

Connected integrated planning to both frontends, allowing cost/time/risk selection and a per-run minimum-quantity override. Corrected native MCP regression to validate actual returned trace evidence in either JSON structured content or textual JSON. Initial integrated-planning test passed; native MCP response-shape assertion required correction. No hosted runtime toggles changed.

## Phase A tool contracts and coverage audit
Compared both registries with the exact 50 mandatory names from the original specification and recorded semantic gaps in docs/TOOL_AUDIT.md. Added top-level typed result contracts for every read-only tool, validated at both direct API and LangGraph boundaries, with output schema/permission metadata. Nested evidence remains flexible JSON; action result schemas are common envelopes. Tests enforce exact name coverage and contract registration. No claim of full mandatory semantics or autonomous LLM execution.

## Phase A worker deployment option and diagnostics
Added an explicitly opt-in PostgreSQL co-located worker with graceful lifespan shutdown, process-local last-tick/failure health state and administrator diagnostics. Event dispatch now detects shortages before queuing analysis and considers recorded open disruptions even when current stock meets demand. On sleeping free web instances the worker stops; it is not an always-on service. No external actions or runtime flags enabled. Added architecture and operations documentation; native MCP/worker deployment and full production review remain separate gates.

## Phase A outstanding purchase compensation
Added separately approved cancellation of outstanding standalone purchase units, with original-price internal budget release, durable cancellation evidence, received-stock preservation, remaining-balance reconciliation and replay protection. Supplier capacity is not automatically restored because a new quote must establish availability. Both frontends expose cancellation requests. No real refund or external supplier transaction. Added disposable regression; CI pending.

## Phase A operational monitoring
Added database-derived reorder thresholds and available-unit gaps, deduplicated daily in-app alerts, administrator refresh action, expiration reconciliation of pending/approved plans and operations, linked agent state synchronization, and worker event/expiry integration. Both workspaces expose a replenishment view. Worker remains opt-in; no automatic purchasing or external notifications. Added disposable regression tests. No migration required.

## Phase A server-backed record navigation
Added server-side search by named linked product, warehouse and supplier records, active/status filters, bounded page size and safe sort options. Both frontends use server pagination on core product, supplier, inventory, quotation and order screens; Next.js and static customer records also use it. Reduced unnecessary Next.js master-record requests for common pages. Remaining lookup dropdowns and other record pages still require dedicated bounded selectors. Added regression for sorting, pagination, linked search and tenant authorization.

## Phase A route planning interface
Replaced raw travel-matrix JSON in Next.js and added the missing structured static workspace route editor. Supports two to twelve named stops, per-stop demand, vehicle capacity, deadline, directional measured travel times, fixed zero diagonal, backend validation and visible optimized-route result. No live geographic routing claims. CI pending.

## Phase A structured governed-tool forms
Replaced raw action-tool JSON entry with typed controls derived from the registered schemas, tenant-scoped record selectors, status-filtered approval targets, automatic request keys and rupee conversion. Added browser regression for actual route creation/optimization and server-backed product search. Corrected the pagination regression's expected product-creation HTTP status. CI pending.

Corrected typed action selectors to use business-record IDs except for notification recipients, which use member user IDs. This preserves the distinction between a workflow run and the user who created it.

## Phase A quotation response and selection
Connected quotation requests to immutable audit-backed recorded offer terms and response references. Added tenant-scoped response capture, eligibility checks, decline, and idempotent selection that creates an existing governed procurement draft. Changed offer terms require a fresh request; selecting a quote does not spend budget or dispatch a supplier order. Both workspaces show response terms and selection controls. Register currently returns the latest 200 requests. No external communication or schema migration. Added regression for authorization, replay and approval.

## Phase A workflow retry and progress
Added complete analysis-input fingerprinting for new queued jobs, persisted exponential backoff and bounded administrator/requester retry, original requester authorization rechecks, due-job selection, and read-only progress with trace IDs and step counts. Both workspaces show checkpoint progress, manual retry and separately governed recovery approval creation. Old partially executed checkpoints without a full fingerprint are marked stale rather than combining inconsistent evidence. No autonomous financial execution or hosted worker activation. Regression tests added; CI pending.

## Phase A document index management and operational export
Added tenant-scoped document register with actual embedding coverage, bounded transactional reindex batches, explicit index removal while retaining historical workflow evidence, PDF upload controls and retrieval-mode selection in both workspaces. Added actual CSV operational summary export with protected spreadsheet status cells and INR budget values. Tests use an injected deterministic embedding result only to validate index management; no external model connection is claimed. CI pending.

Integrated recovery execution: server recalculates and compares selected carrier candidate, persists a separate human-approved Plan, binds the current stock/offer/budget/carrier snapshot, revalidates allocations independently and commits inventory, purchase, internal transport cost and schedule atomically. Existing plan verification now checks integrated schedule evidence. Rescheduling an integrated commitment is blocked until compensation is implemented. Single-order scope; carrier capacity is per shipment, not a shared multi-order fleet. No external booking or financial transaction. CI pending.

Digital twin: organization-wide and selected-order recorded supply graph with products, stock, quotations, shipments and actual internal carrier schedules, bounded scope, historical snapshot retrieval, focusable graph/relationship table in Next.js and relationship view in static workspace. Added warehouse and supplier outage and transit-delay controls plus baseline/scenario comparisons. No invented supplier-to-warehouse links or live tracking. CI pending.

Agent orchestration: optional local model initial selection plus evidence-driven follow-up delegation (six read-only steps maximum), bounded local inference time, direct loopback without proxy, private same-order conversation context, hybrid retrieval when configured with explicit lexical fallback, and deterministic localized summaries in English, Hindi and Marathi with factual trace references. Other languages explicitly fall back to English. Full translations and actual local inference remain unverified; tests inject model selections.

Approved workflow resumption: explicit creator opt-in before separate human approval; co-located worker rechecks current creator role, approval authority and business snapshot, executes only internal records atomically, prevents replay, and disables automatic retry on transactional failure. Default remains manual execution. Added business session throttling for writes and expensive analysis routes, corrected digital twin SQLAlchemy import and regression for worker resumption. Worker interval 30 seconds while hosted process is awake. No production guard bypass.

Hosted configuration reconciliation: activation initially revealed a SQLite fallback. Disabled both integrations, securely restored the dedicated Neon connection and hosted mode, and added fail-closed hosted database initialization so a missing or incorrect database URL cannot silently start a local database. Readiness now reports coarse worker/MCP state. Added secure SMTP STARTTLS support for a provider-supported TLS endpoint; TLS is mandatory before authentication, tokens remain hashed and single-use. Added TLS/token tests with local mail transport stub; real provider configuration and delivery remain pending. Render free standard SMTP ports are blocked, and sleeping free services cannot guarantee continuous processing.

## Local handoff
Replaced obsolete pilot README and reduced dependency file with complete localhost instructions and installation. Added Windows setup/backend/frontend launchers, isolated local database and optional local PostgreSQL/MCP/model switches, localhost default frontend API, integration-isolated tests and a Windows CI setup/readiness job. Local review checklist documents manual acceptance and safe error reporting. No credentials or hosted business data included. Latest Windows job pending.

## Existing-account login correction
Found local database path regression: old instructions used root supplymind.db, while the new launcher selected .local/supplymind.db regardless of existing accounts. Added safe discovery, explicit file selection when ambiguous, versioned migrations and read-only checks for complete unversioned local schemas; no file merge, deletion, credential change or automatic migration stamping. Both frontends now surface session/API errors instead of treating every error as signed out, and Next.js prevents initial identity checks from overwriting later authentication. Added fresh-browser login regression with existing organization and stock plus database-selection tests. No live database modifications.

Added a restart regression using a disposable unversioned SQLite database created by earlier local startup instructions. The test checks that the original account and organization can be used after safe preparation and a separate backend process, without stamping or replacing the database. Also guarded the static interface against stale overlapping identity requests.

## Hosted authentication connectivity correction
Render's complete connection error showed that reachable IPv4 PostgreSQL endpoints rejected TLS initialization because the application user's default ~/.postgresql/root.crt was absent. Subsequent IPv6 attempts reported unreachable network; those were secondary failures. Configured PGSSLROOTCERT=system and PGCONNECT_TIMEOUT=8 on the dedicated Render service without changing the database URL or credentials. Added a hosted connection policy that requires verify-full, defaults to system trust roots (or an explicit provider CA), and a bounded connection timeout. Added CA certificates explicitly to the Docker image and regression coverage for TLS policy. The hosted database management connection showed two existing user records; no accounts were changed. Hosted readiness must be verified after rollout.

## Hosted timeout remediation
The previous deployment failed with certificate verification errors after selecting system trust roots. Configure the explicit Debian CA bundle in Render and Docker rather than relying on the binary driver's OpenSSL default paths; retain verify-full. Both frontend clients now share an on-demand readiness check with bounded polling for cold starts, defer application requests until the database is ready, classify timeout/network/invalid gateway responses and never automatically replay writes. Normal requests have a 45-second deadline and heavier analysis 90 seconds, covering response body reads. No background keep-alive or paid upgrade; free-tier sleep still applies. Live recovery requires deployment verification.

## Disruption management and queue coverage
Added tenant-scoped incident register, manager assignment, assigned-owner escalation, append-only revisioned decisions, notifications and evidence-based resolution with explicit manual attestation where external confirmation is unavailable. Automatic detection covers stock shortages and recorded shipment delays; existing active incidents are deduplicated and resolved incidents are not reopened by recovery execution. Eligible-order enqueue now filters before its explicit 500-order safety bound rather than silently ignoring orders beyond the first 100. Stock/offer snapshots use scoped queries. Both frontends expose incident controls. No schema migration or external dispatch. CI pending.

## Governed multi-order integrated recovery
Added a joint CP-SAT model for 2–20 open orders across products, shared inventory, supplier offer capacities, shared carrier capacities in the selected planning window, order-specific arrival limits and a combined budget. Independent feasibility checks and an unchanged source fingerprint bind a portfolio to its separate approval. Execution creates and verifies child recovery plans, purchases, reservations and carrier schedules in one database transaction; any failed child rolls back the entire batch. Replays return the recorded parent result. Both workspaces expose selection and portfolio approval. Current carrier limit is for selected orders, not a fleet calendar across all existing commitments; no external booking. CI pending.

Portfolio verification fixture corrected to isolate carrier capacity (the first fixture also exceeded the budget). Added a forced second-child failure regression to prove complete rollback of purchases, plans and committed cost before retrying the approved parent.

## Persistent supplier order policies
Added revisioned minimum purchase quantities per recorded supplier offer, controlled by managers/admins and stored in the audited ledger. Enforced by ordinary CP-SAT recovery planning, integrated planning, both portfolio solvers and standalone purchase validation. Current policy participates in plan fingerprints, so an approved proposal becomes stale after a relevant policy change. Default unconfigured minimum remains one unit. Both business-policy interfaces expose management. Regression covers permissions, infeasibility, purchase rejection and stale approval. No schema migration.

## Evidence recommendations, private conversation parity and runtime diagnostics
Added deterministic recommendation rules tied to tool trace IDs, 16 additional draft localized analysis summaries (19 total; four explicit English fallbacks), private conversation controls and scoped credential management in both workspaces, and a system-status view with persisted latest domain-event and tool activity timestamps. Added explicit administrator-only loopback inference/embedding diagnostics (disabled by default, local test doubles in CI, no external calls), 90-day model-context window and workflow-record role scoping. Recommendations remain English; complete business translations and native-speaker review remain outstanding. No schema migration or external integration credentials added.

## Governed integrated shipment replacement
Replaced the integrated-rescheduling block with an explicit separately approved internal carrier replacement. Schedule lineage is derived from immutable predecessor IDs, not ambiguous timestamps. Execution applies only the price difference to committed budget, retains original schedule evidence, checks shared portfolio carrier capacity and prevents replay. Verification reconciles the replacement chain, and the digital twin displays the actual current carrier. Non-integrated schedules remain quote-only. No external cancellation, booking or refund. CI pending.

## Multi-order what-if and operational PDF export
Added isolated multi-order baseline/scenario comparisons for warehouse, supplier and carrier outages, supplier/transit delay and demand increase. Uses the shared-capacity solver with copied inputs, reports full-feasibility and cost/arrival differences only when comparable, and never exposes a scenario fingerprint for approval. Both workspaces have structured controls. Added tenant-scoped PDF operational summary with database-derived status, inventory and INR budget values alongside CSV. Disposable tests verify no operational mutation and actual PDF contents. CI pending.

## Authorization and retrieval hardening
Unified record query authorization so server pagination cannot bypass private-agent, workflow-owner and governance-role checks. Membership is checked before acquiring the organization lock and rechecked after it for writes. Lexical retrieval preserves Unicode combining marks, normalizes new text, filters tenant-scoped candidates before a documented scan bound and reports truncation. Added permission parity and Marathi evidence retrieval tests. Added a dedicated dependency-security CI job for Python and production npm dependency audits; a successful scan is not formal security certification. CI pending.

## Pre-test implementation batch — 2026-12-28

This entry supersedes earlier baseline statements above where later implementation notes conflict with the original milestone table. It does not mark the project release-ready.

- Expanded the LangGraph team to the original specification's one Supervisor plus eight specialist nodes: Inventory Management, Procurement and Supplier, Logistics and Transportation, Disruption Intelligence, Mathematical Optimization, Digital Twin and Simulation, Financial Intelligence, and Governance and Execution. The new specialist separation assigns disruption tools independently from scenario tools, and routes finance/governance evidence to their own nodes. Forecasting remains a registered Inventory capability. Added a regression asserting the nine-role composition and that every advertised specialist tool is present in the callable registry.
- Improved the Next.js global stylesheet with keyboard-visible focus, disabled-control affordances, RTL planning-card/table alignment, narrow-screen form and planning layouts, touch-friendly table scrolling and reduced-motion support. The application already applies locale-based `lang` and `dir` attributes from the saved locale; this batch preserves that behavior.
- Updated the interactive agent inspection utility's label to reflect the nine-role team.
- Planning result cards now recognize all eight specialist keys and render disruption, simulation and governance evidence separately. These are code changes only. The new regression and frontend build/browser behavior must pass CI before this batch is considered verified. This does not complete all original requirements: the original specification's full 23-locale translation quality, Auth0/identity-provider expectations, all 50 tool semantics, full agent checkpoint/resume behavior, provider account verification, benchmarks, security review and production deployment remain separate acceptance gates. Product-scope decisions made later by the project owner continue to govern promoted navigation/features.
- Follow-up CI corrections: the manager's mandatory specialist fallback now appends the renamed `governance` key (not the removed `validation` key); explicit simulation workflow order now matches graph execution order; supplier-failure keyword-routing expectation includes procurement context. Visible planning workflow choices no longer expose a standalone Simulation option; the scenario specialist remains an internal part of resilience/recovery analysis, consistent with the product-scope decision.
- The preceding CI run on the earlier commit reported 12 backend failures, primarily stale role-name expectations and the manager's obsolete mandatory-agent key. Frontend build and dependency-security jobs passed on that run. Corrections above are committed after that run and still require a fresh CI execution; they are not yet verified as passing.

## Consolidated phase acceptance audit — 2026-12-28

This is an implementation audit, not a declaration that every original acceptance criterion is complete. The older M01–M18 baseline table is historical; later sections record subsequent implementation. The following is the current acceptance interpretation:

| Area | Current state | Remaining acceptance work |
|---|---|---|
| Architecture and project setup | Implemented for the current pilot repository; Windows/local launchers, CI and operational documentation exist. | Final architecture diagrams, clean-install user acceptance and reproducible release artifact. |
| Database and persistence | SQLAlchemy/Alembic schema, tenant scoping, PostgreSQL/SQLite CI, durable business and workflow records. | Verify every migration path against a fresh and upgraded database; production backup/restore drill and live hosted readiness after latest deployment. |
| Identity and access | Local account/session authentication, password hashing, rate controls, role checks, separate approval authority and optional verified-email enforcement. | Google OIDC authorization-code sign-in and persisted provider identity linkage are implemented in code; configure the Google Cloud client and callback URL, apply migration 0019, then verify live sign-in. Auth0 is not implemented. Email verification/recovery code exists; end-to-end mail-delivery acceptance and complete role/permission matrix remain. |
| Supply-chain records and workflows | Core products, stock, warehouses, suppliers, offers, customers, orders, receipts, procurement records, shipments, disruptions, approvals, notifications and audit are implemented. | Exercise all lifecycle edge cases and remaining record pages/selectors; no external supplier dispatch, carrier booking or financial transfer. |
| Business tool gateway | Original 50 mandatory names are represented across read and governed-action registries; typed read-output contracts, strict action schemas and explicit authorization/approval handlers exist. New acceptance coverage invokes every registered read tool against a seeded tenant snapshot and validates output contracts. | Some tools intentionally report scoped/limited semantics (e.g. configured ETA, internal tracking, demo-only writes). Remaining action lifecycle acceptance and domain edge-case coverage are added but not yet executed. |
| Agentic orchestration | Supervisor plus eight specialist nodes, deterministic and optional model-based routing, bounded delegation, tool evidence and persisted workflow progress. | The deterministic tool workflow has native LangGraph checkpoint/resume persisted in bounded JSON and per-step commits. The separate nine-role model-assisted agent-team graph is still synchronous and does not yet persist per-specialist checkpoints; complete durable resume across that graph remains. |
| Optimization and planning | CP-SAT single and multi-order integrated planning, capacity/budget/deadline constraints, independent validation, approvals and transactional internal execution. | Validate larger realistic datasets, route/geographic assumptions, shared fleet calendar limits and performance benchmarks. |
| Disruption and recovery | Incident lifecycle, shortage/shipment-delay detection, affected-order analysis, recovery candidates, approved internal recovery and monitoring. | Validate external event feeds and operational thresholds; no live tracking or external recovery transactions. |
| Scenario / simulation backend | Isolated scenario comparisons and retained scenario code are available internally. | Not promoted as a standalone product feature per project scope; do not re-add Digital Twin or What-if Simulation navigation. |
| Knowledge and documents | Tenant-scoped text knowledge, lexical retrieval, optional PostgreSQL vector retrieval, document index management, bounded PDF extraction, optional local OCR and invoice reconciliation. | Validate grounded retrieval across realistic document corpora, file lifecycle/retention and OCR environment; semantic retrieval needs configured embeddings and provider testing. |
| MCP and integrations | Optional scoped read-only MCP transport; n8n, Resend, Twilio, Sarvam and Exotel adapters; Langfuse tracing. | Protocol/provider account tests, consent, webhook delivery and callback verification with real test accounts; hosted MCP and worker security review. |
| Localization | 23 locale choices, RTL handling, selected static UI dictionaries, translated evidence summaries, explicit-consent Sarvam text translation, and an on-demand UI catalogue translation action for the primary navigation/common controls using the 23-language Sarvam-Translate model. | The dynamic catalogue covers primary navigation, common controls, workspace descriptions and the application subtitle, but not every page-specific form hint or error string. Native-speaker review and rendered UI QA remain. |
| Frontend and UX | Next.js workspace and legacy static workspace, responsive styles, accessible labels/focus, server-backed pagination on key screens, structured forms and browser smoke suite. | Finish browser smoke on both interfaces, manual 320/390px and desktop review, keyboard/screen-reader checks, visual consistency and loading/error/empty-state acceptance across every page. |
| Reporting and data workspace | Executive reports, CSV/PDF exports, spreadsheet profiling, joins, pivots and bounded formula-safe XLSX export. | Reconcile outputs against representative tenant data and manually verify generated spreadsheets in supported office software. |
| Security and release | Request protections, tenant/role enforcement, dependency audit, PostgreSQL CI, production startup guard and operations runbook. | Independent security review, threat model, penetration/injection tests, secrets/provider review and formal release sign-off. Production remains disabled. |
| Deployment and operations | Render/Vercel project references and local setup/CI are documented; deployment configuration is not equivalent to a production release. | Verify current hosted commit, Neon connectivity, provider secrets, backup/restore drill, worker/MCP operations and rollback procedure. |

### Latest browser/Windows verification follow-up

- CI run 52203497147: Windows-local, SQLite, PostgreSQL, frontend and dependency-security passed; browser failed because its mobile test still searched for the old visible button name `Menu` after the button received an explicit accessible name.
- Corrected `tests/browser_smoke.py` to target `Open navigation menu` and committed as `4345bb4b8ef9f4eee99d6060eedfe1aae51ecc68` on `main`.
- CI run 52205954041 was triggered by that correction. At the time of this note, frontend and dependency-security had passed; browser, Windows-local, SQLite and PostgreSQL were still running. No claim of a fully green run is made until all six jobs complete successfully.

## Implementation follow-up — Google identity and scope correction

- Added Google OpenID Connect authorization-code sign-in: short-lived state/nonce cookie, code exchange, RS256 signature verification using Google's JWKS, issuer/audience/expiry/nonce checks, verified-email-only linking, and persisted provider subject. No Google access/refresh tokens are stored.
- Added `auth_identities` and additive Alembic migration `0019_google_identity`; hosted readiness now requires that revision. Added Google start/callback rate limits, deployment environment documentation, and a sign-in entry point in the Next.js account screen.
- Google Cloud client creation, exact callback registration, secret configuration and live provider sign-in are intentionally deferred to the later verification/configuration phase. The production startup guard remains active.
- Corrected the internal scenario specialist's name and purpose: it is a resilience scenario capability, not a promoted Digital Twin product feature.
- Remaining implementation gaps are still tracked honestly: complete per-tool semantic behavior and acceptance coverage, durable checkpoint/resume for the separate LLM specialist graph, complete translations across all 23 locales, native-speaker review, external provider account setup, and independent security/release review. These are not marked complete by this commit.
- Per instruction, no test suites or live provider verification were run as part of this implementation-only pass.

## Durable model-assisted agent execution

- Added `POST /api/v1/organizations/{org_id}/agent-team/jobs` to start a nine-role LangGraph run and persist its first native checkpoint in the tenant-scoped `AgentRun.result` JSON.
- Added `POST /api/v1/organizations/{org_id}/agent-runs/{run_id}/resume` to advance exactly one specialist/report graph segment from the last checkpoint. Each request commits its own checkpoint; the route revalidates requester permissions and the full current tool snapshot fingerprint before continuing. Changed business inputs make the run STALE rather than mixing evidence.
- Added a maximum of two manual retries for failed runs that have a prior durable checkpoint. Checkpoint payloads remain server-side and are removed from API serialization; the client receives only checkpoint availability and progress metadata.
- Connected the Next.js Planning Assistant to the checkpointed API and added acceptance coverage for a complete multi-request run. The previous synchronous `/copilot` and `/agent-team` APIs remain for compatibility.
- Added a read-tool acceptance test that invokes every registered read-only tool against a seeded tenant snapshot and validates each result against its Pydantic output contract. This test and the new agent checkpoint test were added but intentionally not run in this implementation-only pass.

## Localization implementation update

- Updated the Sarvam translation adapter to default to `sarvam-translate:v1`, which supports English plus all 22 scheduled Indian languages in formal mode; Mayura remains selectable for its smaller conversational-language subset. Language codes are validated, text input is bounded to the provider's 2,000-character limit, and the application's Odia `or-IN` locale is mapped to the text-translation API's `od-IN` code.
- Added adapter acceptance coverage for an extended locale (Bodo) and documented model coverage. This enables explicit-consent translation requests across all 23 locales.
- Static frontend UI dictionaries and native-speaker-reviewed copy are still incomplete. The translation API capability is not a claim that every frontend label is automatically localized; the remaining UI catalogue and native-language review stay on the implementation/verification list.
