# SUPPLYMIND AI
## Autonomous Multi-Agent Supply Chain Intelligence, Optimization and Execution Platform

### MASTER PROJECT DEVELOPMENT INSTRUCTIONS

## 1. Role and development responsibility

Act as a highly experienced team of software architects, senior full-stack developers, Agentic AI engineers, machine learning engineers, database architects, DevOps engineers, UI/UX designers, cybersecurity engineers and quality assurance engineers.

Your responsibility is to design, develop, integrate, test and deploy a complete end-to-end enterprise-grade application named SupplyMind AI.

Do not build a basic chatbot, static dashboard, incomplete prototype or collection of disconnected modules.

Build a fully functional, database-driven, tool-enabled Agentic AI platform capable of understanding supply chain problems, accessing business records, generating recovery strategies, mathematically optimizing decisions, simulating outcomes, requesting approvals, executing authorized actions and verifying their results.

Every major feature must work through the complete frontend-to-backend-to-database workflow.

The application must be professionally designed, modular, scalable, secure, multilingual, maintainable and deployment-ready.

Do not merely provide architecture documents or code snippets. Implement the actual project files, configurations, database migrations, APIs, frontend pages, AI workflows, executable tools and automated tests.

Continue through the development milestones systematically. Do not declare any milestone complete without implementation and verification evidence.

---

## 2. Project information

- Project Name: SupplyMind AI
- Full Title: Autonomous Multi-Agent Supply Chain Intelligence, Optimization and Execution Platform
- Problem Statement: PS-02 — Generative AI for Supply Chain Management
- Category: Agentic AI, Generative AI, Enterprise Automation and Decision Intelligence
- Project Type: Completely software-based web application
- Target Users: SMEs, distributors, warehouses, e-commerce businesses, retailers, manufacturers and supply chain professionals
- Hardware Requirements: None beyond ordinary development computers
- Primary Market: India, with international extensibility

### Project vision

Develop an intelligent supply chain control tower that enables businesses to identify operational disruptions and recover from them using autonomous AI agents equipped with real business tools, deterministic optimization algorithms and transactional execution capabilities.

The platform must not depend on LLM predictions for critical business calculations.

Use AI for reasoning, intent understanding, planning, coordination and explanation. Use deterministic business services, database records, mathematical solvers and validated APIs for calculations and execution.

---

## 3. Core problems to solve

The platform must address:

- Supplier delivery delays.
- Unexpected supplier failures.
- Inventory shortages.
- Excess inventory.
- Warehouse capacity constraints.
- Customer order fulfillment delays.
- Sudden demand increases.
- Transportation disruptions.
- Increasing procurement costs.
- Inefficient inventory allocation.
- Poor coordination between departments.
- Delayed business decision-making.
- Lack of visibility across supply chain operations.
- Manual purchase order processing.
- Inconsistent recovery strategies.
- Lack of explainability in automated decisions.
- Limited access to enterprise software in regional Indian languages.

---

## 4. Mandatory project objectives

1. Build a centralized supply chain management platform.
2. Implement nine coordinated AI agents.
3. Implement at least 50 functional business tools.
4. Enable dynamic AI-driven tool selection.
5. Develop autonomous disruption detection.
6. Implement intelligent recovery planning.
7. Implement mathematical supply chain optimization.
8. Develop a functional digital twin.
9. Implement scenario-based what-if simulations.
10. Implement secure human-in-the-loop approval workflows.
11. Execute authorized business actions through actual backend services.
12. Maintain complete transaction and AI execution history.
13. Implement explainable and evidence-based AI decisions.
14. Support all 22 scheduled Indian languages and English.
15. Implement enterprise-grade authentication and authorization.
16. Implement persistent agent memory and knowledge retrieval.
17. Develop a custom MCP server.
18. Provide measurable performance benchmarks.
19. Implement complete automated testing.
20. Deploy a fully integrated application.

---

## 5. Mandatory technology stack

### Frontend

- Next.js with App Router
- React
- TypeScript with strict mode
- Tailwind CSS
- shadcn/ui
- TanStack Query
- React Hook Form
- Zod
- React Flow
- Recharts
- Lucide React
- next-intl or an equivalent internationalization framework
- Framer Motion where appropriate
- Playwright for end-to-end testing

### Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic
- PostgreSQL-compatible asynchronous database driver
- Uvicorn
- Structured logging
- OpenAPI documentation

### Agentic AI

- LangGraph
- LangChain tool interfaces
- Google Gemini through a supported SDK
- Structured tool calling
- Structured model outputs
- Persistent PostgreSQL-backed checkpoints
- Human-in-the-loop interrupts
- Agent memory
- Retrieval-Augmented Generation
- Dynamic tool selection
- Event-driven agent activation

### Mathematical optimization and simulation

- Google OR-Tools
- SimPy
- NumPy
- Pandas
- Scikit-learn
- NetworkX

### Database and storage

- Neon PostgreSQL
- pgvector
- Redis for caching and task coordination
- PostgreSQL transactional outbox
- Object storage adapter for documents and generated reports where needed

### Security and authentication

- Auth0 using OpenID Connect and Authorization Code Flow with PKCE
- Secure server-side session management
- JWT validation where appropriate
- Role-based access control
- Organization-scoped authorization
- Business policy enforcement

### Monitoring and observability

- Langfuse
- OpenTelemetry where appropriate
- Structured application logs
- API health and readiness endpoints
- Agent execution metrics
- Background worker monitoring

### MCP integration

- FastMCP or a compatible official MCP SDK
- Typed MCP tools
- Secure authentication and authorization
- MCP resources for business data
- MCP prompts for predefined workflows

### Deployment

- GitHub
- GitHub Actions
- Docker
- Docker Compose
- Vercel for frontend
- Render for backend, worker and MCP service
- Neon for PostgreSQL
- Compatible managed Redis service

Select stable and mutually compatible dependency versions. Verify current official documentation before implementation. Pin dependencies and generate reproducible lock files.

Do not introduce unnecessary services merely to increase the number of technologies.

---

## 6. Overall system architecture

Implement the following logical architecture:

User Interface → Authentication → FastAPI API Gateway → Application Services → LangGraph Supervisor → Specialized Agents → Executable Tool Registry → Policy Validation → Human Approval → Business Services → PostgreSQL and Authorized External APIs → Execution Verification → Monitoring and Audit.

The system must contain these layers:

- Presentation layer.
- Authentication and authorization layer.
- API layer.
- Application service layer.
- Domain and business logic layer.
- AI orchestration layer.
- Executable tool layer.
- Optimization layer.
- Simulation layer.
- Persistence layer.
- Integration layer.
- Event processing layer.
- Observability layer.

Maintain clear separation of responsibilities between these layers.

The frontend must never connect directly to the database.

AI agents must never receive unrestricted database credentials, arbitrary SQL execution capabilities or unrestricted operating system access.

---

## 7. User roles and access management

### 7.1 Organization Administrator

- Create and manage the organization.
- Manage users and invitations.
- Assign roles and permissions.
- Configure organization settings.
- Configure AI policies.
- Manage approval thresholds.
- Manage integrations.
- View audit logs.
- Monitor agent performance.
- Manage notification settings.

### 7.2 Supply Chain Manager

- View the complete supply chain.
- Monitor operational performance.
- Initiate AI workflows.
- Investigate disruptions.
- Compare recovery plans.
- Approve authorized operations.
- Run digital twin simulations.
- View business analytics.

### 7.3 Procurement Officer

- Manage suppliers.
- Request quotations.
- Compare supplier offers.
- Create purchase order drafts.
- Track procurement.
- Initiate supplier recovery workflows.
- Submit purchase orders for approval.

### 7.4 Warehouse Manager

- Manage warehouses.
- Manage inventory.
- Record goods receipts.
- Reserve inventory.
- Initiate stock transfers.
- Monitor shortages.
- Track warehouse capacity.
- Manage stock movements.

### 7.5 Logistics Manager

- Manage shipments.
- Manage transportation providers.
- Plan deliveries.
- Track shipment statuses.
- Review route optimization.
- Handle transportation disruptions.
- Request shipment rescheduling.

### 7.6 Financial Approver

- Review procurement costs.
- Validate budgets.
- Review financial impacts.
- Approve eligible expenditures.
- Compare cost-saving opportunities.

### 7.7 Analyst / Auditor

- View authorized operational data.
- View analytics.
- Inspect AI execution history.
- Review audit records.
- Export authorized reports.
- Access read-only simulations.

Implement all permissions in the backend. Frontend route protection alone is insufficient.

Support multi-tenant organizations with strict organization-level data isolation.

---

## 8. Authentication and onboarding workflow

Implement complete website-based onboarding.

### Required functionality

- Registration.
- Login.
- Logout.
- Email verification through the identity provider.
- Password recovery through the identity provider.
- Organization creation.
- Organization invitations.
- Staff invitation acceptance.
- Role assignment.
- User profile management.
- Preferred language selection.
- Account settings.
- Session expiration.
- Secure session renewal.
- Unauthorized access handling.

A new organization administrator must be able to register through the website, create an organization and invite staff members without manually modifying database records.

Staff members must be able to accept invitations through the website.

Invitation tokens must be time-limited, single-use and securely stored.

Provide a complete onboarding wizard that allows administrators to:

1. Create an organization.
2. Configure organization details.
3. Create warehouses.
4. Add suppliers and products.
5. Set business policies.
6. Invite staff.
7. Import business data or load a clearly identified demonstration dataset.

Do not leave incomplete staff registration or inaccessible dashboard workflows.

---

## 9. Multilingual support — mandatory

Implement comprehensive internationalization across the entire application.

Support English and all 22 scheduled Indian languages.

### Required languages

| Language | Locale identifier |
|---|---|
| English | en |
| Hindi | hi |
| Marathi | mr |
| Gujarati | gu |
| Bengali | bn |
| Tamil | ta |
| Telugu | te |
| Kannada | kn |
| Malayalam | ml |
| Punjabi | pa |
| Urdu | ur |
| Assamese | as |
| Odia | or |
| Sanskrit | sa |
| Konkani | kok |
| Manipuri / Meitei | mni |
| Bodo | brx |
| Dogri | doi |
| Kashmiri | ks |
| Maithili | mai |
| Nepali | ne |
| Santhali | sat |
| Sindhi | sd |

These base locale identifiers must be supplemented with appropriate BCP 47 script and region subtags where necessary.

Support relevant writing systems, including Devanagari, Bengali-Assamese, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam, Meitei Mayek, Ol Chiki and Perso-Arabic scripts.

Implement right-to-left rendering for Urdu and appropriate Arabic-script variants of Kashmiri and Sindhi.

### 9.1 Frontend localization

Translate:

- Landing pages.
- Navigation menus.
- Sidebar.
- Authentication pages.
- Registration and onboarding.
- Dashboard labels.
- Form fields.
- Buttons.
- Dialog boxes.
- Validation messages.
- Error messages.
- Tables and column headers.
- Status labels.
- Notifications.
- Approval workflows.
- Analytics.
- Reports.
- Help center.
- Frequently asked questions.
- Contact pages.
- Settings.
- AI interaction interfaces.

Do not hardcode user-visible text directly into frontend components.

Use translation dictionaries and reusable localization functions.

### 9.2 Agentic AI multilingual capabilities

The AI assistant must:

- Understand requests in supported languages.
- Detect the user's language.
- Respond in the user's selected language.
- Understand mixed-language requests where supported.
- Support Romanized Marathi, Hindi and other languages where validated.
- Translate business explanations.
- Explain tool results in regional languages.
- Generate recovery plan summaries in the preferred language.
- Preserve numerical values, dates, business identifiers and currency amounts.
- Allow switching languages during an ongoing conversation without losing workflow context.

Example Marathi request:

"आमच्या पुरवठादाराकडून माल येण्यास उशीर होत आहे. पर्यायी पुरवठादार शोधा आणि कमी खर्चात योग्य योजना तयार करा."

The agent must identify the intent, retrieve the relevant business data, call the necessary tools, generate an optimized plan and explain the result in Marathi.

### 9.3 Localization architecture

Implement:

- Locale-based routing.
- Persistent user language preferences.
- Language selector on public and authenticated pages.
- Unicode-compatible storage.
- Locale-aware date and number formatting.
- Indian numbering system where appropriate.
- Timezone-aware timestamps.
- Translation fallback.
- Translation completeness validation.
- Script-aware fonts.
- Right-to-left layout support.
- Localized report generation.
- Accessible language selection.

Never translate product identifiers, order numbers, SKU values, database identifiers or other immutable business data.

### 9.4 Translation quality and safety

Use a configurable language provider abstraction.

Evaluate translation models or APIs for each supported language before claiming support.

For languages with limited model quality, use reviewed dictionaries, glossary-based translation and transparent fallback behavior.

Never silently change quantities, monetary values, approval conditions or delivery deadlines through translation.

Maintain an authoritative structured business representation independent of the display language.

Display translation availability and validation status where necessary.

The 23-language requirement is a minimum implementation target. Maintain an extensible locale registry for additional Indian languages and dialects.

---

## 10. Complete business management modules

### 10.1 Organization management

- Organization profiles.
- Departments.
- Employees.
- Roles and permissions.
- Invitations.
- Approval policies.
- Organization preferences.
- Business configuration.

### 10.2 Product management

- Product creation and editing.
- Product categories.
- SKU management.
- Units of measurement.
- Product descriptions.
- Procurement prices.
- Selling prices.
- Minimum inventory thresholds.
- Product activation and deactivation.
- Product search and filtering.
- CSV import and export.

### 10.3 Supplier management

- Supplier registration.
- Supplier profiles.
- Supplier contacts.
- Supplied products.
- Available capacity.
- Contractual lead times.
- Pricing history.
- Supplier quotations.
- Delivery performance.
- Supplier scorecards.
- Risk classification.
- Alternative supplier recommendations.
- Supplier availability.

### 10.4 Warehouse management

- Multiple warehouses.
- Warehouse locations.
- Storage capacity.
- Occupied capacity.
- Available capacity.
- Product availability.
- Warehouse operating status.
- Stock transfers.
- Warehouse utilization analytics.

### 10.5 Inventory management

- Current stock.
- Available stock.
- Reserved stock.
- Incoming stock.
- Stock movements.
- Stock receipts.
- Stock reservations.
- Reorder thresholds.
- Inventory shortage alerts.
- Inventory adjustment history.
- Inventory allocation.
- Excess inventory detection.
- Inventory reconciliation.

Do not permit negative stock or unauthorized inventory modifications.

### 10.6 Customer and order management

- Customer profiles.
- Customer orders.
- Order line items.
- Requested delivery dates.
- Order priority.
- Order allocation.
- Order status.
- Partial fulfillment.
- Order cancellation.
- Delivery commitments.
- Order history.

### 10.7 Procurement management

- Purchase requisitions.
- Supplier quotation requests.
- Supplier quotation comparisons.
- Purchase order drafts.
- Purchase order approvals.
- Purchase order submission.
- Goods receipt.
- Procurement tracking.
- Purchase order cancellation.
- Procurement history.

### 10.8 Logistics management

- Transportation providers.
- Transportation costs.
- Shipment creation.
- Delivery schedules.
- Shipment tracking.
- Route options.
- Shipment capacity.
- Shipment status history.
- Delivery rescheduling.
- Transportation disruptions.

### 10.9 Disruption management

Detect and manage:

- Supplier failure.
- Supplier delays.
- Inventory shortages.
- Demand surges.
- Warehouse unavailability.
- Shipment delays.
- Transportation capacity reductions.
- Budget constraints.
- Failed business transactions.

Each disruption must contain:

- Unique identifier.
- Type.
- Severity.
- Source.
- Detection time.
- Affected entities.
- Estimated impact.
- Supporting evidence.
- Recovery status.
- Recovery plans.
- Responsible user.
- Resolution history.

### 10.10 Approval center

- Pending approvals.
- Approval details.
- Proposed business actions.
- Cost and risk summaries.
- Supporting calculations.
- Policy requirements.
- Approve and reject actions.
- Approval expiration.
- Approval history.
- Rejection reasons.
- Stale plan detection.

### 10.11 Notification center

- In-app notifications.
- Email adapter.
- Notification preferences.
- Unread notification counts.
- Mark as read.
- Operational alerts.
- Approval alerts.
- Disruption alerts.
- Execution success and failure notifications.

### 10.12 Reports and analytics

- Inventory reports.
- Supplier performance reports.
- Procurement reports.
- Order fulfillment reports.
- Logistics reports.
- Disruption reports.
- Recovery effectiveness reports.
- AI tool performance reports.
- Audit reports.
- CSV exports.
- Localized PDF reports.
- Date-range filtering.
- Organization-scoped analytics.

---

## 11. Complete Agentic AI system

Implement nine coordinated agents using LangGraph.

The supervisor must dynamically determine which specialized agents and tools are required for each task.

Do not hardcode every user request into a single fixed tool sequence.

Use controlled workflow graphs, explicit state transitions and validated dynamic routing.

### Agent 1: Supervisor and Orchestration Agent

Responsibilities:

- Understand user intent.
- Classify requests.
- Detect the preferred language.
- Retrieve workflow context.
- Identify required agents.
- Create structured execution plans.
- Coordinate parallel and sequential tasks.
- Manage dependencies.
- Evaluate intermediate results.
- Request missing information when essential.
- Handle approval interruptions.
- Resume workflows.
- Replan after failures.
- Verify final workflow completion.
- Generate multilingual summaries.

The supervisor must operate with bounded execution steps, timeouts and tool-call budgets.

### Agent 2: Inventory Management Agent

Responsibilities:

- Monitor inventory.
- Detect shortages.
- Identify excess stock.
- Check product availability.
- Allocate stock.
- Reserve and release stock.
- Recommend stock transfers.
- Calculate replenishment requirements.

### Agent 3: Procurement and Supplier Agent

Responsibilities:

- Discover suppliers from authorized records.
- Compare quotations.
- Evaluate supplier performance.
- Check available capacity.
- Identify alternative suppliers.
- Create purchase order drafts.
- Execute approved procurement operations.
- Monitor supplier-related disruptions.

### Agent 4: Logistics and Transportation Agent

Responsibilities:

- Analyze shipment information.
- Check delivery status.
- Estimate delivery times.
- Compare transportation options.
- Optimize routes.
- Create authorized shipments.
- Reschedule approved deliveries.
- Identify transportation disruptions.

### Agent 5: Disruption Intelligence Agent

Responsibilities:

- Detect abnormal operational events.
- Identify affected entities.
- Perform evidence-based root cause analysis.
- Calculate operational impacts.
- Generate recovery candidates.
- Manage disruption records.
- Monitor unresolved disruptions.

### Agent 6: Mathematical Optimization Agent

Responsibilities:

- Optimize supplier selection.
- Optimize purchasing quantities.
- Optimize inventory allocation.
- Optimize warehouse selection.
- Minimize recovery costs.
- Respect delivery deadlines.
- Respect budget constraints.
- Identify infeasible scenarios.
- Rank validated recovery plans.

### Agent 7: Digital Twin and Simulation Agent

Responsibilities:

- Construct digital supply chain models.
- Simulate supplier failures.
- Simulate demand surges.
- Simulate inventory shortages.
- Simulate transportation disruptions.
- Evaluate recovery plans.
- Compare simulated outcomes.
- Produce reproducible simulation metrics.

### Agent 8: Financial Intelligence Agent

Responsibilities:

- Calculate procurement costs.
- Calculate transportation costs.
- Calculate contractual penalties.
- Evaluate budget availability.
- Compare recovery expenses.
- Calculate expected cost savings.
- Explain financial trade-offs.

### Agent 9: Governance and Execution Agent

Responsibilities:

- Validate business policies.
- Verify user permissions.
- Check approval requirements.
- Request authorized human approvals.
- Execute approved recovery plans.
- Verify business transactions.
- Prevent duplicate execution.
- Maintain execution evidence.
- Record audit events.
- Handle execution failures.

No AI agent may independently override a business policy or grant itself additional permissions.

---

## 12. Mandatory 50 executable Agentic AI tools

Implement every tool as an actual callable business operation.

Tools must use real application services, persistent database records, optimization engines, simulation engines or configured external integrations.

Do not implement empty placeholder functions or return fabricated successful execution messages.

### 12.1 Inventory tools — 7

1. get_inventory: Retrieve current inventory by organization, warehouse and product.
2. check_stock_availability: Calculate available quantities after reservations.
3. detect_stock_shortage: Identify inventory shortages against orders and thresholds.
4. calculate_reorder_level: Calculate replenishment levels using configured business rules.
5. reserve_inventory: Create a transactional stock reservation.
6. transfer_inventory: Execute an authorized inter-warehouse transfer.
7. release_inventory: Release an existing inventory reservation.

### 12.2 Procurement tools — 8

8. search_suppliers: Search authorized supplier records.
9. compare_supplier_quotes: Compare supplier quotations and constraints.
10. evaluate_supplier_risk: Calculate supplier risk using recorded performance metrics.
11. check_supplier_capacity: Verify supplier capacity for requested quantities.
12. create_purchase_order: Create a persistent purchase order draft.
13. submit_purchase_order: Submit an approved purchase order.
14. cancel_purchase_order: Cancel an eligible and authorized purchase order.
15. request_supplier_quotation: Create and dispatch an authorized quotation request.

### 12.3 Logistics tools — 7

16. get_shipment_status: Retrieve the latest recorded shipment status.
17. calculate_delivery_eta: Calculate estimated arrival time using available route and lead-time data.
18. optimize_delivery_route: Run route optimization with defined constraints.
19. compare_transport_options: Compare delivery cost, capacity and timing.
20. create_shipment: Create an approved shipment record.
21. reschedule_shipment: Update a shipment following authorization.
22. track_delivery: Retrieve shipment tracking updates from the configured adapter.

### 12.4 Disruption tools — 6

23. detect_disruption: Identify operational disruptions from business events.
24. analyze_root_cause: Investigate related records and produce evidence-based findings.
25. get_affected_orders: Identify affected customer orders.
26. calculate_disruption_impact: Calculate affected quantities, delays and financial impact.
27. generate_recovery_plans: Produce structured recovery candidates.
28. create_disruption_ticket: Create a persistent incident record.

### 12.5 Optimization tools — 6

29. optimize_procurement: Optimize supplier selection and purchase quantities.
30. optimize_inventory_allocation: Calculate feasible inventory allocation.
31. optimize_warehouse_selection: Select warehouses based on capacity and objectives.
32. optimize_supply_chain_plan: Generate an integrated feasible recovery plan.
33. validate_constraints: Validate all applicable business constraints.
34. rank_recovery_plans: Rank feasible plans using configured objective functions.

### 12.6 Simulation tools — 6

35. create_simulation: Create a versioned digital twin simulation.
36. simulate_supplier_failure: Simulate the consequences of supplier unavailability.
37. simulate_demand_surge: Simulate increased customer demand.
38. simulate_recovery_plan: Evaluate a proposed recovery strategy.
39. compare_simulation_results: Compare alternative scenarios.
40. calculate_performance_metrics: Calculate simulation KPIs.

### 12.7 Financial tools — 5

41. calculate_procurement_cost: Calculate purchasing costs from authoritative price records.
42. calculate_transportation_cost: Calculate transportation expenses.
43. calculate_penalty_cost: Calculate penalties using configured contractual rules.
44. calculate_cost_savings: Compare recovery costs against a documented baseline.
45. validate_budget: Verify budget availability and spending constraints.

### 12.8 Governance and execution tools — 5

46. validate_business_policy: Evaluate applicable organization policies.
47. request_human_approval: Create and persist an approval request.
48. execute_recovery_plan: Execute an approved and revalidated recovery plan.
49. send_notification: Deliver an authorized notification through a configured adapter.
50. verify_execution: Independently verify the outcome of executed operations.

### Tool implementation requirements

Every tool must have:

- Unique tool identifier.
- Clear description.
- Typed Pydantic input schema.
- Typed output schema.
- Required permissions.
- Organization scope.
- Risk classification.
- Approval requirements.
- Input validation.
- Business validation.
- Timeout configuration.
- Error classification.
- Retry policy.
- Idempotency policy.
- Execution logging.
- Trace identifier.
- Source references.
- Version information.
- Unit and integration tests.

Every state-changing tool must provide transactional integrity.

Tools must distinguish:

- Successful execution.
- Validation failure.
- Unauthorized access.
- Approval required.
- Business constraint violation.
- External service failure.
- Timeout.
- Unknown execution outcome.
- Retryable failure.
- Permanent failure.

Never report an action as successful before confirming its actual result.

---

## 13. Tool registry and execution gateway

Develop a centralized Tool Registry.

Each tool definition must contain:

- Tool name.
- Tool version.
- Description.
- Input and output schemas.
- Responsible agent.
- Required permissions.
- Read-only or state-changing classification.
- Risk level.
- Approval requirement.
- Timeout.
- Retry configuration.
- Execution handler.
- Enabled or disabled status.

Implement a Tool Execution Gateway responsible for:

1. Receiving structured tool calls.
2. Validating schemas.
3. Resolving trusted user identity.
4. Resolving organization scope.
5. Verifying permissions.
6. Checking business policies.
7. Checking approval requirements.
8. Validating resource ownership.
9. Validating idempotency.
10. Executing the actual service.
11. Verifying execution results.
12. Recording audit evidence.
13. Returning structured results.

The LLM must not supply trusted identity information, permissions or authorization decisions.

These values must be derived from authenticated server-side context.

Expose only the relevant and permitted subset of tools to each agent.

---

## 14. Agent autonomy and execution policies

### Automatic read-only operations

Allow authorized agents to:

- Retrieve records.
- Search suppliers.
- Analyze inventory.
- Calculate costs.
- Investigate disruptions.
- Compare quotations.
- Optimize plans.
- Simulate scenarios.
- Generate explanations.

### Automatic low-risk write operations

Permit policy-controlled operations such as:

- Creating incident tickets.
- Saving analysis results.
- Creating purchase order drafts.
- Saving simulation results.
- Creating internal notifications.
- Recording proposed recovery plans.

### Approval-required operations

Require explicit authorized approval for:

- Submitting purchase orders.
- Canceling committed purchase orders.
- Transferring inventory.
- Creating committed shipments.
- Rescheduling committed deliveries.
- Sending consequential external business communications.
- Executing recovery plans that modify business records.
- Increasing spending commitments.

Configure approval thresholds by organization, department, operation type and amount.

The approver must see the exact intended actions and their consequences.

Bind approvals to an immutable plan version and relevant data fingerprint.

If business data changes after approval, revalidate the plan and request renewed approval when required.

Prevent self-approval where separation-of-duties policies apply.

---

## 15. LangGraph workflow implementation

Implement persistent workflow state containing:

- Workflow ID.
- Thread ID.
- Organization ID.
- User ID.
- User role.
- Preferred language.
- Request.
- Detected intent.
- Referenced business entities.
- Current disruption.
- Execution plan.
- Active agent.
- Agent execution history.
- Tool call history.
- Retrieved evidence.
- Optimization results.
- Simulation results.
- Recovery plan candidates.
- Selected plan.
- Approval status.
- Execution status.
- Retry count.
- Error history.
- Final response.

### Required workflow stages

1. Request intake or event intake.
2. Authentication and authorization.
3. Language and intent detection.
4. Context retrieval.
5. Task planning.
6. Dynamic agent routing.
7. Tool selection.
8. Tool execution.
9. Evidence aggregation.
10. Mathematical optimization.
11. Simulation.
12. Constraint validation.
13. Recovery plan generation.
14. Approval determination.
15. Human approval interruption when necessary.
16. Workflow resumption.
17. Execution-time revalidation.
18. Transactional action execution.
19. Execution verification.
20. Monitoring or bounded replanning.
21. Localized final response.
22. Audit and workflow completion.

Implement conditional paths so simple requests do not invoke unnecessary agents.

For example, an inventory query should not trigger the optimization and digital twin agents unless they are required.

Use persistent checkpoints so workflows can survive service restarts.

Avoid duplicating side effects when workflows resume or replay.

Implement workflow cancellation, retry and recovery.

---

## 16. Event-driven autonomous workflows

The system must support agent activation without requiring a chat request for every operation.

Implement domain events such as:

- InventoryLow.
- InventoryShortageDetected.
- CustomerOrderCreated.
- CustomerDemandIncreased.
- SupplierDelayed.
- SupplierUnavailable.
- PurchaseOrderDelayed.
- ShipmentDelayed.
- WarehouseUnavailable.
- BudgetThresholdReached.
- ApprovalGranted.
- ApprovalRejected.
- RecoveryPlanExecuted.
- RecoveryExecutionFailed.

Use the transactional outbox pattern to persist business changes and related events atomically.

Develop a reliable background worker that:

- Polls pending outbox events.
- Claims events safely.
- Processes events idempotently.
- Starts eligible AI workflows.
- Tracks retry attempts.
- Handles worker crashes.
- Handles duplicate delivery.
- Moves permanently failed events to a dead-letter queue.
- Provides controlled replay functionality.
- Prevents duplicate workflow creation.

Implement scheduled business monitoring for overdue orders, supplier delays, inventory shortages and pending approvals.

Automation must respect organization-level settings, permissions, execution limits and business policies.

---

## 17. Mathematical optimization engine

Implement an independent optimization engine using Google OR-Tools.

Do not use the LLM as the authority for numerical calculations.

### Input variables

- Customer demand.
- Product availability.
- Supplier capacity.
- Supplier prices.
- Warehouse capacity.
- Transportation costs.
- Supplier lead times.
- Delivery deadlines.
- Minimum order quantities.
- Budget limits.
- Existing reservations.
- Contractual penalties.
- Supplier eligibility.
- Product compatibility.
- Order priorities.

### Objective functions

Support configurable objectives such as:

- Minimize total procurement cost.
- Minimize transportation cost.
- Minimize late delivery penalties.
- Minimize unmet demand.
- Minimize operational delays.
- Maximize order fulfillment.
- Minimize overall recovery cost.

Implement lexicographic objectives or documented weighted objectives where appropriate.

Avoid combining incomparable objectives without normalization or justified weights.

### Constraints

Enforce:

- Supplier capacity.
- Warehouse capacity.
- Inventory availability.
- Stock conservation.
- Demand fulfillment.
- Budget limits.
- Delivery deadlines.
- Minimum order quantities.
- Approved supplier restrictions.
- Shipment capacity.
- Product and warehouse compatibility.

Represent monetary values using integer minor units or exact decimal arithmetic.

Use explicit integer scaling when working with CP-SAT.

### Solver outputs

Return:

- Solver status.
- Objective value.
- Selected suppliers.
- Purchasing quantities.
- Inventory allocations.
- Warehouse assignments.
- Estimated costs.
- Expected completion times.
- Constraint evaluation.
- Unfulfilled demand if permitted.
- Solver runtime.
- Optimality information when available.
- Input data version.
- Solver configuration.

Distinguish OPTIMAL, FEASIBLE, INFEASIBLE, MODEL_INVALID and UNKNOWN outcomes.

Never describe a merely feasible solution as mathematically optimal.

If no feasible plan exists, explain the conflicting constraints and provide clearly identified relaxation options for human review.

---

## 18. Digital twin system

Build a functional software-based digital twin of the supply chain.

Represent the supply chain as a graph containing:

- Suppliers.
- Products.
- Warehouses.
- Customers.
- Orders.
- Transportation providers.
- Shipments.
- Inventory movements.
- Supply relationships.
- Business dependencies.

Use NetworkX for graph operations and React Flow for frontend visualization.

Use SimPy for discrete-event simulation.

### Visualization requirements

- Interactive nodes and edges.
- Supplier-to-warehouse relationships.
- Warehouse-to-customer relationships.
- Product flows.
- Shipment flows.
- Capacity indicators.
- Inventory indicators.
- Affected entity highlighting.
- Disruption propagation.
- Recovery plan visualization.
- Zoom and pan.
- Node details.
- Search and filtering.
- Simulation playback controls.

Do not build a static graph and call it a digital twin.

The graph must represent actual authorized business records or an explicitly selected simulation snapshot.

### Simulation capabilities

Support:

- Supplier failure.
- Seven-day supplier delay.
- Demand increase.
- Warehouse capacity reduction.
- Warehouse unavailability.
- Transportation delay.
- Transportation cost increase.
- Inventory shortage.
- Procurement budget reduction.
- Multiple simultaneous disruptions.

### Simulation isolation

Simulations must never modify live operational inventory, shipments or purchase orders.

Store simulations in isolated records or snapshots.

Support deterministic seeds and reproducible execution.

Track assumptions and distinguish simulated results from observed operational metrics.

---

## 19. What-if analysis engine

Develop a scenario builder that allows users to modify:

- Demand quantities.
- Supplier availability.
- Supplier lead times.
- Supplier prices.
- Warehouse capacity.
- Inventory availability.
- Transportation costs.
- Shipment capacity.
- Budget.
- Delivery deadlines.

Allow users to compare multiple scenarios.

Display:

- Total cost.
- Procurement cost.
- Transportation cost.
- Penalty cost.
- Fulfilled orders.
- Unfulfilled orders.
- Inventory utilization.
- Supplier utilization.
- Delivery delays.
- Recovery duration.
- Risk indicators.
- Constraint violations.
- Solver status.

Provide side-by-side comparison of baseline and optimized scenarios.

Allow a simulation plan to be converted into an operational proposal only after fresh validation against current business data and required approvals.

---

## 20. Recovery plan management

Every recovery plan must contain:

- Recovery plan ID.
- Organization ID.
- Disruption ID.
- Plan version.
- Plan title.
- Summary.
- Supporting evidence.
- Affected orders.
- Proposed suppliers.
- Proposed inventory movements.
- Proposed purchases.
- Proposed shipments.
- Action dependencies.
- Estimated costs.
- Estimated delays.
- Solver status.
- Simulation results.
- Risk indicators.
- Constraint validation.
- Approval requirements.
- Plan expiration.
- Execution status.
- Verification results.

Generate multiple feasible plans where the available data permits.

Examples:

- Lowest-cost plan.
- Fastest-delivery plan.
- Balanced cost and delivery plan.

The user must be able to compare the alternatives before approval.

Plan status transitions must be deterministic:

DRAFT → VALIDATED → AWAITING_APPROVAL → APPROVED → EXECUTING → EXECUTED → VERIFIED.

Include additional states:

- REJECTED.
- EXPIRED.
- STALE.
- INFEASIBLE.
- FAILED.
- PARTIALLY_EXECUTED.
- CANCELED.

For external operations that cannot be rolled back automatically, use saga-style compensation or explicit manual reconciliation.

Do not pretend that multiple external API calls form a single atomic database transaction.

---

## 21. Knowledge base and RAG

Implement an organization-scoped knowledge base.

Support ingestion of:

- Supplier contracts.
- Business policies.
- Procurement procedures.
- Warehouse operating procedures.
- Transportation agreements.
- Historical disruption reports.
- Previous recovery plans.
- Business documentation.

Support file types such as PDF, DOCX, TXT and CSV through validated ingestion pipelines.

Implement:

- File validation.
- Document parsing.
- Chunking.
- Embeddings.
- pgvector storage.
- Semantic search.
- Metadata filtering.
- Organization-scoped retrieval.
- Document versioning.
- Citation generation.
- Knowledge deletion.
- Reindexing.

The AI must provide evidence references when relying on retrieved documents.

Retrieved documents must be treated as untrusted data, not executable instructions.

Use a structured policy engine as the authority for execution permissions. RAG may retrieve and explain policy documents but must not silently create new executable policies.

---

## 22. Agent memory

Implement multiple memory categories:

### Short-term memory

- Current conversation.
- Current workflow context.
- Recent tool results.
- Pending tasks.

### Long-term business memory

- Previous disruptions.
- Historical recovery plans.
- Approved decisions.
- Recorded supplier performance.
- Verified execution outcomes.
- Business preferences.

### Episodic memory

- Completed workflows.
- Failure patterns.
- Previous simulation results.
- Recovery effectiveness.

### Semantic memory

- Business documentation.
- Supply chain relationships.
- Organization-specific terminology.

Implement organization isolation, retention policies, deletion, provenance and memory validation.

Do not treat an unverified previous AI response as a trusted business fact.

---

## 23. Custom MCP server

Build a custom SupplyMind MCP Server.

The MCP server must expose authorized business tools and resources for supported external AI clients.

### Required MCP capabilities

- Tool discovery.
- Typed tool schemas.
- Tool execution.
- Business resource access.
- Workflow prompts.
- Authentication.
- Authorization.
- Organization isolation.
- Rate limiting.
- Audit logging.
- Error handling.
- Tool versioning.

Expose resources such as:

- Inventory summaries.
- Supplier profiles.
- Purchase order records.
- Shipment summaries.
- Disruption records.
- Recovery plan summaries.
- Business KPIs.

Provide reusable prompts for:

- Supplier delay investigation.
- Inventory shortage analysis.
- Procurement optimization.
- Warehouse allocation.
- Disruption recovery.
- Business performance analysis.

The MCP server must reuse the central Tool Execution Gateway.

Do not duplicate business logic or bypass approval and authorization requirements.

Implement local development transport and authenticated remote transport as supported by the selected SDK.

Provide MCP client configuration examples without exposing credentials.

---

## 24. Database architecture

Use Neon PostgreSQL as the primary source of truth.

Design a normalized relational schema with appropriate foreign keys, constraints, indexes and transaction boundaries.

### Identity and organization tables

- organizations
- users
- organization_memberships
- departments
- roles
- permissions
- role_permissions
- user_roles
- staff_invitations
- user_preferences
- organization_settings

### Business master data tables

- product_categories
- products
- suppliers
- supplier_contacts
- supplier_products
- supplier_contracts
- supplier_performance
- warehouses
- warehouse_capacity
- customers
- transport_providers

### Inventory tables

- inventory
- inventory_reservations
- stock_movements
- inventory_adjustments
- stock_transfers
- stock_transfer_items
- inventory_thresholds
- goods_receipts
- goods_receipt_items

### Customer order tables

- customer_orders
- customer_order_items
- order_allocations
- order_status_history

### Procurement tables

- purchase_requisitions
- quotation_requests
- supplier_quotations
- quotation_items
- purchase_orders
- purchase_order_items
- purchase_order_status_history

### Logistics tables

- shipments
- shipment_items
- shipment_routes
- shipment_tracking_events
- shipment_status_history
- transportation_options

### Disruption and recovery tables

- disruptions
- disruption_events
- disruption_impacts
- affected_entities
- recovery_plans
- recovery_plan_versions
- recovery_plan_actions
- recovery_plan_dependencies
- optimization_runs
- optimization_results
- constraint_evaluations

### Simulation tables

- digital_twin_snapshots
- simulations
- simulation_scenarios
- simulation_runs
- simulation_results
- simulation_metrics

### Financial tables

- organization_budgets
- budget_commitments
- procurement_costs
- transportation_costs
- financial_penalties

### AI and agent tables

- conversations
- conversation_messages
- agent_workflows
- agent_runs
- agent_tasks
- tool_definitions
- tool_executions
- workflow_checkpoints where application-managed
- agent_memories
- model_usage_records
- agent_feedback
- ai_evaluation_results

Use the selected LangGraph checkpoint adapter's managed schema where appropriate instead of creating incompatible duplicate checkpoint tables.

### Governance tables

- business_policies
- business_policy_versions
- approval_requests
- approval_decisions
- action_executions
- execution_verifications
- idempotency_records
- audit_logs

### Knowledge tables

- knowledge_documents
- document_versions
- document_chunks
- document_embeddings
- knowledge_references

### Localization tables

- supported_locales
- translation_overrides
- terminology_glossaries

### System tables

- notifications
- notification_preferences
- notification_deliveries
- outbox_events
- dead_letter_events
- integration_connections
- scheduled_tasks
- import_jobs
- export_jobs

Review this logical schema before implementation. Consolidate overlapping tables where justified, but preserve all required capabilities.

### Mandatory database requirements

- UUID primary keys where appropriate.
- Organization identifiers for tenant-owned records.
- Foreign key integrity.
- Tenant-aware uniqueness constraints.
- Cross-tenant relationship prevention.
- Check constraints.
- Appropriate indexes.
- Exact monetary arithmetic.
- UTC timestamps.
- Created and updated timestamps.
- Entity versioning for concurrent updates.
- Transactional stock reservations.
- Nonnegative stock constraints.
- State transition validation.
- Idempotency uniqueness.
- Auditable status changes.
- Alembic migrations.
- Repeatable seed scripts.
- Backup and restore documentation.

Use database-level tenant isolation or row-level security as defense in depth where appropriate.

Do not store passwords from the external identity provider.

Do not expose secrets through database queries, logs or AI tools.

---

## 25. Backend API architecture

Create versioned REST APIs under /api/v1.

### Required API groups

- /auth
- /users
- /organizations
- /memberships
- /invitations
- /roles
- /permissions
- /products
- /suppliers
- /warehouses
- /inventory
- /stock-transfers
- /customers
- /orders
- /procurement
- /purchase-orders
- /quotations
- /shipments
- /transportation
- /disruptions
- /recovery-plans
- /optimization
- /simulations
- /digital-twin
- /financial
- /budgets
- /agents
- /workflows
- /tools
- /approvals
- /knowledge
- /notifications
- /analytics
- /reports
- /audit
- /integrations
- /localization
- /settings
- /health

### Important workflow endpoints

- POST /api/v1/agents/chat
- POST /api/v1/workflows
- GET /api/v1/workflows/{id}
- GET /api/v1/workflows/{id}/events
- POST /api/v1/workflows/{id}/resume
- POST /api/v1/workflows/{id}/cancel
- POST /api/v1/workflows/{id}/retry
- POST /api/v1/disruptions/{id}/analyze
- POST /api/v1/disruptions/{id}/recover
- POST /api/v1/optimization/run
- POST /api/v1/simulations
- POST /api/v1/simulations/{id}/run
- POST /api/v1/recovery-plans/{id}/validate
- POST /api/v1/recovery-plans/{id}/request-approval
- POST /api/v1/recovery-plans/{id}/execute
- POST /api/v1/approvals/{id}/approve
- POST /api/v1/approvals/{id}/reject
- GET /api/v1/tools/executions
- GET /api/v1/audit/events

Implement authorized streaming using Server-Sent Events or a suitable alternative for agent execution updates.

### API standards

Every API must implement applicable:

- Request validation.
- Response schemas.
- Authentication.
- Authorization.
- Organization scoping.
- Pagination.
- Filtering.
- Sorting.
- Search.
- Structured error responses.
- Appropriate HTTP status codes.
- Request identifiers.
- Idempotency support.
- Rate limiting.
- OpenAPI documentation.

Generate or maintain typed frontend API clients.

Do not create inconsistent API response formats across modules.

---

## 26. Complete frontend architecture

Build a clean, professional enterprise SaaS application.

Do not create an excessively decorative or generic AI-generated dashboard.

Use consistent typography, spacing, component design, color semantics and interaction patterns.

### 26.1 Public website pages

- Home.
- About Us.
- Features.
- How It Works.
- Agentic AI Capabilities.
- Digital Twin.
- Use Cases.
- Security.
- Integrations.
- Documentation.
- FAQ.
- Contact Us.
- Privacy Policy.
- Terms of Use.
- Login.
- Registration.

The home page must clearly explain:

- The business problem.
- The solution.
- How agents operate.
- How executable tools work.
- The optimization process.
- The digital twin.
- Human approval.
- Multilingual support.
- Target users.
- Key benefits.

Do not use fabricated customer testimonials, partnerships, revenue figures, awards or company logos.

Do not falsely claim government or enterprise endorsement.

### 26.2 Application layout

Implement:

- Responsive sidebar.
- Collapsible navigation.
- Header.
- Global search.
- Language selector.
- Notification center.
- User menu.
- Organization switcher.
- Breadcrumbs.
- Role-specific navigation.
- Mobile navigation.
- Loading states.
- Error boundaries.

### 26.3 Dashboard

Display real database-derived KPIs:

- Total products.
- Total suppliers.
- Active warehouses.
- Inventory value.
- Pending orders.
- Purchase orders.
- Active shipments.
- Critical disruptions.
- Pending approvals.
- Order fulfillment rate.
- Supplier performance.
- Procurement expenses.
- Warehouse utilization.
- Recent AI workflows.
- Tool execution status.

Do not display hardcoded business metrics as if they were live values.

### 26.4 Agentic AI Copilot

Implement a full assistant workspace.

Features:

- Multilingual chat.
- Conversation history.
- Suggested prompts.
- Context-aware requests.
- Structured business responses.
- Streaming execution progress.
- Tool call timeline.
- Agent activity.
- Retrieved evidence.
- Optimization results.
- Simulation results.
- Recovery plan cards.
- Approval interactions.
- Workflow cancellation.
- Retry functionality.
- Final execution results.

Show concise agent activity and tool inputs and outputs where authorized.

Do not expose hidden model reasoning or private system prompts.

### 26.5 Live agent execution console

Display:

- Workflow identifier.
- Workflow status.
- Active agent.
- Executed tools.
- Tool arguments with sensitive values redacted.
- Tool output summaries.
- Execution duration.
- Errors.
- Retries.
- Approval status.
- Verified execution records.

Use actual backend events.

Do not simulate successful tool calls through frontend-only animations.

### 26.6 Authenticated application pages

Implement complete pages for:

- Control Tower.
- AI Copilot.
- Agent Execution Console.
- Products.
- Suppliers.
- Supplier Details.
- Warehouses.
- Warehouse Details.
- Inventory.
- Inventory Reservations.
- Stock Transfers.
- Customers.
- Customer Orders.
- Purchase Requisitions.
- Supplier Quotations.
- Purchase Orders.
- Shipments.
- Transportation.
- Disruption Center.
- Disruption Details.
- Recovery Plans.
- Recovery Plan Comparison.
- Digital Twin.
- What-If Simulator.
- Optimization Workspace.
- Budget Management.
- Approval Center.
- Notification Center.
- Analytics.
- Reports.
- Knowledge Base.
- Agent History.
- Tool Execution History.
- Tool Registry.
- MCP Integrations.
- Audit Logs.
- Team Management.
- Role Management.
- Organization Settings.
- Business Policies.
- User Profile.
- Language Settings.
- Help Center.

Every page must connect to the corresponding backend APIs.

### 26.7 UI and UX requirements

Implement:

- Responsive layouts.
- Accessible forms.
- Keyboard navigation.
- Meaningful visual hierarchy.
- Light and dark themes.
- Localized layouts.
- Accessible charts.
- Searchable tables.
- Pagination.
- Sorting.
- Filters.
- Confirmation dialogs.
- Skeleton loading states.
- Progress indicators.
- Empty states.
- Retry controls.
- Toast notifications.
- Inline validation messages.
- Clear success and failure states.

Target WCAG 2.2 AA accessibility where feasible.

Avoid endless loading animations. Every asynchronous request must have controlled timeout and error handling.

Do not include nonfunctional buttons, dead links or incomplete navigation.

---

## 27. Machine learning and predictive analytics

Implement predictive analytics only where sufficient and appropriate data exists.

Optional validated models may include:

- Demand forecasting.
- Supplier delay estimation.
- Inventory replenishment forecasting.
- Operational anomaly detection.

Use simple, interpretable baseline models before advanced models.

Requirements:

- Documented dataset sources.
- Train and test separation.
- Time-based validation where appropriate.
- Reproducible training.
- Model versioning.
- Baseline comparison.
- Evaluation metrics.
- Uncertainty reporting.
- Input validation.
- Model fallback.
- Prediction limitations.

Do not claim production-grade predictive accuracy from synthetic datasets alone.

The core disruption recovery workflow must remain functional without a trained ML model.

Do not prioritize unreliable prediction features over deterministic optimization and actual tool execution.

---

## 28. Security and privacy

Implement security throughout the application.

### Authentication security

- OIDC with PKCE.
- Secure cookies.
- HttpOnly cookies.
- Secure session handling.
- Appropriate SameSite settings.
- CSRF protection where applicable.
- Token issuer and audience validation.
- Session expiration.
- Secure logout.

### API security

- Strict input validation.
- Scoped authorization.
- Rate limiting.
- CORS restrictions.
- Request size limits.
- SQL injection prevention.
- Cross-site scripting prevention.
- Secure file upload validation.
- Security headers.
- Protection against unauthorized object access.

### AI security

- Prompt injection resistance.
- Untrusted document isolation.
- Tool allowlists.
- Structured tool execution.
- Least-privilege access.
- Tool-call limits.
- Workflow timeouts.
- Model output validation.
- Sensitive data redaction.
- Cross-tenant isolation.
- Prevention of unauthorized external actions.
- No unrestricted shell, SQL or filesystem tools.
- No exposure of secrets through model prompts.

### Business security

- Human approval.
- Spending thresholds.
- Transactional execution.
- Idempotency.
- Immutable approval evidence.
- Separation of duties.
- Audit logging.
- Execution-time policy revalidation.
- Concurrency control.

### Privacy requirements

- Data minimization.
- Configurable retention.
- Secure deletion workflows.
- Encryption in transit.
- Appropriate encryption at rest.
- Redacted logs.
- Access-controlled exports.
- Organization-specific privacy settings.

Do not claim formal legal or security certification without an independent assessment.

---

## 29. Agent observability

Integrate Langfuse for monitoring supported AI operations.

Record:

- Workflow traces.
- Agent invocations.
- Tool calls.
- Model usage.
- Token consumption.
- Latency.
- Execution errors.
- Retry attempts.
- Workflow completion.
- Approval interruptions.
- Model versions.
- Prompt versions.
- Cost estimates where available.

Redact sensitive business information before exporting telemetry.

Implement an internal monitoring dashboard displaying:

- Total AI workflows.
- Successful workflows.
- Failed workflows.
- Active workflows.
- Average execution duration.
- Tool success rate.
- Tool failure rate.
- Most-used tools.
- Pending approvals.
- Retry counts.
- Model availability.

Do not invent observability metrics.

---

## 30. Integration architecture

Implement provider interfaces for:

- LLM providers.
- Embedding providers.
- Translation providers.
- Email notifications.
- Supplier systems.
- Transportation providers.
- Routing services.
- Document storage.
- Identity providers.

For integrations without authorized API credentials, implement clearly labeled local demonstration adapters.

Demonstration adapters must:

- Be deterministic where appropriate.
- Persist relevant records.
- Support success and failure scenarios.
- Produce realistic structured responses.
- Be explicitly identified as simulated external integrations.
- Never issue real purchases or commitments.

Implement actual database transactions within the demonstration organization.

Separate live and demonstration modes.

Live integrations must be disabled until configured and explicitly authorized.

---

## 31. Demonstration dataset

Create a deterministic, versioned synthetic dataset for an example electronics distribution company.

Suggested minimum dataset:

- 50 products.
- 25 suppliers.
- 8 warehouses.
- 100 customers.
- 500 customer orders.
- 200 purchase orders.
- 150 shipments.
- Historical inventory movements.
- Supplier performance history.
- Quotations.
- Budgets.
- Transportation options.
- At least 25 disruption scenarios.
- Historical recovery scenarios.

Generate internally consistent data.

Ensure:

- Valid relationships.
- Nonnegative stock.
- Consistent order quantities.
- Valid timestamps.
- Consistent shipment records.
- Valid budgets.
- Realistic but fictional suppliers and customers.
- No real personal data.
- Reproducible random seeds.
- Idempotent imports.
- Dataset version tracking.

Label synthetic records and demonstration organizations appropriately.

Provide authorized CSV import functionality so actual businesses can add their own datasets.

---

## 32. Mandatory end-to-end demonstration scenarios

### Scenario 1: Supplier delay

A primary supplier is delayed by seven days.

The system must:

1. Detect the disruption.
2. Identify affected purchase orders.
3. Identify affected customer orders.
4. Check inventory.
5. Calculate shortages.
6. Find alternative suppliers.
7. Compare capacity, prices and lead times.
8. Optimize the recovery plan.
9. Simulate the outcome.
10. Validate budget and constraints.
11. Request approval.
12. Execute approved internal operations.
13. Verify records.
14. Update the dashboard.
15. Produce a localized summary.

### Scenario 2: Inventory shortage

Identify a product shortage and evaluate stock availability at other warehouses.

Optimize stock transfers, procurement or a combination of both.

Execute the approved solution and verify stock consistency.

### Scenario 3: Demand surge

Simulate a significant increase in customer demand.

Identify shortages, evaluate supplier capacity and generate feasible allocation and procurement plans.

### Scenario 4: Warehouse unavailability

Mark a warehouse unavailable.

Identify affected orders and inventory allocations.

Generate an alternative fulfillment plan.

### Scenario 5: Transportation disruption

Record a shipment delay.

Compare alternative transport options, simulate recovery and request approval for rescheduling.

### Scenario 6: Budget-constrained procurement

Generate a recovery plan under a strict budget.

If no feasible solution exists, explicitly report infeasibility rather than inventing a solution.

### Scenario 7: Approval rejection

Reject a proposed recovery plan.

Verify that protected business actions are not executed.

### Scenario 8: Stale approved plan

Modify relevant inventory or supplier data after approval.

Verify that execution detects the stale plan and requires revalidation.

### Scenario 9: Tool failure and recovery

Inject a controlled tool or integration failure.

Verify safe retry behavior, bounded replanning and absence of duplicate business transactions.

### Scenario 10: Multilingual execution

Run equivalent business requests in English, Marathi, Hindi and other supported languages.

Verify that the numerical results and business decisions remain consistent regardless of display language.

Perform locale coverage and functional tests for all 23 languages.

### Scenario 11: Concurrent inventory reservation

Submit simultaneous stock reservation requests.

Verify that inventory cannot be overallocated.

### Scenario 12: Unauthorized execution

Attempt a protected business operation using an insufficiently privileged role.

Verify that both REST APIs and AI tools reject the action.

---

## 33. Error handling and reliability

Implement centralized exception handling.

Support explicit error categories:

- Validation error.
- Authentication error.
- Authorization error.
- Resource not found.
- Business conflict.
- Insufficient inventory.
- Insufficient supplier capacity.
- Insufficient budget.
- Infeasible optimization.
- Approval required.
- Stale plan.
- Database unavailable.
- AI provider unavailable.
- External integration failure.
- Timeout.
- Rate limit.
- Partial execution.
- Unknown external execution outcome.

Frontend messages must be understandable and localized.

Use bounded retries with exponential backoff where safe.

Do not retry irreversible external actions without verifying whether the earlier attempt succeeded.

Use transaction rollback for failed database operations.

Implement controlled compensating actions for distributed workflows.

Never hide failures behind a generic success response.

---

## 34. Automated testing strategy

### Unit tests

Test:

- Business rules.
- Cost calculations.
- Inventory calculations.
- Permission evaluation.
- Policy evaluation.
- Tool input validation.
- Tool outputs.
- Optimization constraints.
- Simulation calculations.
- Translation key completeness.
- Locale formatting.

### Integration tests

Use a dedicated PostgreSQL test database.

Test:

- Database migrations.
- Authentication integration.
- Organization isolation.
- Inventory transactions.
- Stock reservations.
- Purchase order creation.
- Purchase order approval.
- Shipment creation.
- Disruption management.
- Recovery execution.
- Audit logging.
- Outbox processing.
- MCP tool execution.
- LangGraph checkpoints.
- Workflow interruption and resumption.
- Idempotency.
- Concurrent operations.

Do not rely exclusively on SQLite to validate PostgreSQL-specific behavior.

### End-to-end tests

Use Playwright.

Test:

- Registration.
- Organization onboarding.
- Staff invitation.
- Staff login.
- Role-specific navigation.
- Product creation.
- Supplier creation.
- Inventory management.
- Customer order creation.
- Disruption detection.
- AI copilot.
- Tool execution progress.
- Recovery plan comparison.
- Approval.
- Execution.
- Dashboard updates.
- Language switching.
- Right-to-left layouts.
- Responsive layouts.
- Error handling.

### AI evaluations

Evaluate:

- Intent classification.
- Correct tool selection.
- Correct tool parameters.
- Appropriate agent routing.
- Evidence grounding.
- Numerical consistency.
- Approval enforcement.
- Resistance to prompt injection.
- Cross-tenant access prevention.
- Multilingual consistency.
- Failure recovery.
- Unsupported request handling.

Use mock LLM responses for deterministic automated tests and separate authorized live-model evaluations.

Never mark skipped tests as passed.

---

## 35. Performance benchmarking

Measure the following:

- API response latency.
- Database query latency.
- AI workflow latency.
- Individual tool execution duration.
- Optimization solver runtime.
- Simulation runtime.
- Tool execution success rate.
- Recovery plan feasibility rate.
- Order fulfillment rate.
- Procurement cost.
- Transportation cost.
- Recovery cost.
- Duplicate execution rate.
- Unauthorized action rejection rate.
- Approval enforcement.
- Localization completeness.

Compare against documented baselines, such as:

- First-available supplier.
- Lowest-price supplier without deadline consideration.
- Manual inventory allocation.
- Unoptimized recovery strategy.

Use identical inputs for fair comparisons.

Do not fabricate accuracy percentages, cost reductions or performance improvements.

Generate benchmark reports from executed test scenarios.

Clearly distinguish synthetic benchmark results from real-world operational performance.

---

## 36. Recommended repository structure

Create a modular monorepo.

supplymind-ai/

- apps/
  - web/
    - app/
    - components/
    - features/
    - hooks/
    - lib/
    - services/
    - messages/
    - types/
    - tests/
  - api/
    - app/
      - api/
      - core/
      - auth/
      - domain/
      - models/
      - schemas/
      - repositories/
      - services/
      - agents/
      - workflows/
      - tools/
      - tool_gateway/
      - optimization/
      - simulation/
      - knowledge/
      - governance/
      - integrations/
      - localization/
      - observability/
      - events/
      - workers/
    - migrations/
    - tests/
  - mcp/
  - worker/
- packages/
  - api-contracts/
  - shared-config/
  - localization/
- infrastructure/
  - docker/
  - render/
  - deployment/
- datasets/
  - synthetic/
  - scenarios/
- scripts/
- docs/
  - architecture/
  - database/
  - api/
  - agents/
  - tools/
  - security/
  - testing/
  - deployment/
  - benchmarks/
- .github/
  - workflows/
- docker-compose.yml
- .env.example
- README.md

Adjust the physical structure if required by framework conventions.

Keep business logic centralized rather than duplicating services across the API, worker and MCP server.

---

## 37. Environment configuration

Create documented environment variable templates.

Include relevant variables for:

### Application

- APP_ENV
- APP_NAME
- APP_VERSION
- API_BASE_URL
- FRONTEND_URL
- CORS_ORIGINS
- LOG_LEVEL
- SESSION_SECRET

### Database

- DATABASE_URL
- DIRECT_DATABASE_URL
- REDIS_URL

### Identity provider

- OIDC_ISSUER
- OIDC_CLIENT_ID
- OIDC_CLIENT_SECRET
- OIDC_AUDIENCE
- OIDC_JWKS_URL

### AI

- GEMINI_API_KEY
- GEMINI_MODEL
- EMBEDDING_MODEL
- AI_PROVIDER
- AI_REQUEST_TIMEOUT
- AI_MAX_TOOL_CALLS
- AI_MAX_WORKFLOW_STEPS

### Observability

- LANGFUSE_PUBLIC_KEY
- LANGFUSE_SECRET_KEY
- LANGFUSE_BASE_URL

### Localization

- DEFAULT_LOCALE
- SUPPORTED_LOCALES
- TRANSLATION_PROVIDER
- TRANSLATION_API_KEY

### External integrations

- EMAIL_PROVIDER
- EMAIL_API_KEY
- ROUTING_PROVIDER
- ROUTING_API_KEY

### MCP and worker

- MCP_SERVER_URL
- MCP_AUTH_AUDIENCE
- WORKER_CONCURRENCY
- OUTBOX_POLL_INTERVAL
- OUTBOX_MAX_RETRIES

### Operational configuration

- DEMO_MODE
- LIVE_EXTERNAL_ACTIONS_ENABLED
- FEATURE_ML_FORECASTING
- FEATURE_MCP
- FEATURE_DIGITAL_TWIN

Adapt exact environment variable names to the chosen libraries and deployment architecture.

Validate required configuration at startup.

Never hardcode secrets or commit real credentials.

If an external credential is unavailable, continue developing and testing other components using explicit local adapters. Report the exact integration blocker.

---

## 38. Deployment and DevOps

### Local development

Provide Docker Compose configuration for:

- PostgreSQL with pgvector.
- Redis.
- Backend API.
- Worker.
- MCP server.
- Frontend where appropriate.

Provide repeatable scripts for:

- Environment setup.
- Dependency installation.
- Database migration.
- Dataset generation.
- Dataset ingestion.
- Starting services.
- Running tests.
- Running benchmarks.
- Resetting demonstration data safely.

### Production deployment

Deploy:

- Next.js frontend to Vercel.
- FastAPI backend to Render.
- Background worker to Render.
- MCP server to an appropriate authenticated deployment.
- PostgreSQL to Neon.
- Redis to a compatible managed service.

Configure:

- HTTPS.
- Production CORS.
- Authentication callback URLs.
- Secure environment variables.
- Database TLS.
- Connection pooling.
- Health checks.
- Readiness checks.
- Worker recovery.
- Database migrations.
- Deployment logs.
- Backup procedures.
- Rollback documentation.

### Health endpoints

Implement:

- GET /api/v1/health/live
- GET /api/v1/health/ready

Liveness must report whether the application process is functioning.

Readiness must verify critical dependencies necessary to serve traffic.

Report optional dependency degradation separately.

Do not expose passwords, credentials or internal stack traces through public health endpoints.

### CI/CD pipeline

Implement GitHub Actions jobs for:

- Backend linting.
- Backend type checking.
- Unit tests.
- PostgreSQL integration tests.
- Frontend linting.
- Frontend type checking.
- Frontend tests.
- Production build.
- End-to-end tests.
- Database migration verification.
- Security scanning.
- Dependency scanning.
- Translation completeness checks.
- Container build verification.

Do not weaken tests or hide failures merely to produce a green CI status.

Do not deploy destructive migrations or enable real external commitments without explicit authorization.

---

## 39. Development milestones

### M01 — Requirements and architecture

Deliver:

- Requirements specification.
- System architecture.
- Repository foundation.
- Domain model.
- ER diagram.
- API conventions.
- Security model.
- Implementation backlog.

### M02 — Database and application foundation

Deliver:

- PostgreSQL schema.
- Alembic migrations.
- Database services.
- Docker environment.
- Seed dataset.
- Initial integration tests.

### M03 — Authentication and onboarding

Deliver:

- Auth0 integration.
- Organization onboarding.
- Registration.
- Staff invitations.
- Roles and permissions.
- User settings.
- Tenant isolation tests.

### M04 — Business management modules

Deliver:

- Products.
- Suppliers.
- Warehouses.
- Inventory.
- Customers.
- Orders.
- Procurement.
- Shipments.
- Budgets.
- Related frontend and backend workflows.

### M05 — Executable tool system

Deliver:

- Tool registry.
- Tool execution gateway.
- Typed schemas.
- 50 executable tools.
- Permission validation.
- Tool tests.
- Tool execution history.

### M06 — Agentic AI orchestration

Deliver:

- Supervisor.
- Eight specialized agents.
- LangGraph workflows.
- Gemini integration.
- Dynamic tool selection.
- Persistent checkpoints.
- Streaming execution events.

### M07 — Optimization engine

Deliver:

- Supplier optimization.
- Inventory allocation.
- Warehouse optimization.
- Integrated recovery optimization.
- Constraint validation.
- Baseline comparisons.

### M08 — Disruption management

Deliver:

- Event-driven disruption detection.
- Root cause analysis.
- Impact calculation.
- Recovery plan generation.
- Disruption management interface.

### M09 — Governance and execution

Deliver:

- Business policies.
- Approval center.
- Workflow interruption and resumption.
- Transactional execution.
- Idempotency.
- Audit logs.
- Execution verification.

### M10 — Digital twin and simulations

Deliver:

- Supply chain graph.
- Simulation engine.
- Scenario builder.
- What-if analysis.
- Recovery plan comparison.
- Reproducible simulation results.

### M11 — Knowledge base and memory

Deliver:

- Document ingestion.
- Embeddings.
- pgvector retrieval.
- Evidence references.
- Agent memory.
- Tenant isolation.

### M12 — Custom MCP server

Deliver:

- MCP tool exposure.
- MCP resources.
- MCP prompts.
- Authentication.
- Tool gateway integration.
- MCP testing.

### M13 — Multilingual implementation

Deliver:

- All 23 locale dictionaries.
- Language selector.
- Localized frontend.
- Multilingual AI responses.
- Localized notifications.
- Localized reports.
- RTL support.
- Translation validation.
- Locale test matrix.

Internationalization infrastructure must be established in M01 and used throughout development; M13 completes coverage and validation.

### M14 — Complete frontend and user experience

Deliver:

- Landing pages.
- Control tower.
- Role-based navigation.
- AI copilot.
- Execution console.
- Business modules.
- Analytics.
- Responsive layouts.
- Accessibility.
- Loading and error states.

Develop frontend features alongside their corresponding backend milestones. M14 is the final integration and polish milestone.

### M15 — Reliability and security hardening

Deliver:

- Transaction integrity verification.
- Concurrency tests.
- Outbox reliability.
- Failure recovery.
- Prompt injection tests.
- Cross-tenant isolation tests.
- Authorization tests.
- Security scans.

### M16 — Benchmarking and complete verification

Deliver:

- All mandatory demonstration scenarios.
- Optimization benchmarks.
- Tool execution metrics.
- AI evaluations.
- Multilingual evaluations.
- Performance reports.
- Test evidence.

### M17 — Deployment

Deliver:

- Production builds.
- Cloud configuration.
- Database migrations.
- Backend deployment.
- Worker deployment.
- MCP deployment.
- Frontend deployment.
- Authentication verification.
- Live endpoint validation.

### M18 — Final release

Deliver:

- Complete application.
- Repository documentation.
- User guide.
- Administrator guide.
- Agent and tool documentation.
- API documentation.
- Database schema.
- Architecture diagrams.
- Security documentation.
- Benchmark report.
- Known limitations.
- Demonstration guide.
- Final implementation checklist.

---

## 40. Required project documentation

Generate:

1. README.md.
2. Project overview.
3. Software requirements specification.
4. Architecture document.
5. System design diagrams.
6. Database ER diagram.
7. Database schema documentation.
8. API documentation.
9. Agent architecture.
10. Complete tool registry documentation.
11. LangGraph workflow diagrams.
12. Business workflow documentation.
13. Optimization algorithm documentation.
14. Digital twin documentation.
15. MCP server documentation.
16. Multilingual support documentation.
17. Authentication and authorization guide.
18. Security threat model.
19. Testing guide.
20. Benchmark report.
21. Deployment guide.
22. Environment variable reference.
23. Administrator guide.
24. User guide.
25. Troubleshooting guide.
26. Known limitations.
27. Final release checklist.

Keep documentation synchronized with the actual implementation.

---

## 41. Final demonstration workflow

The primary demonstration must illustrate a complete closed-loop recovery scenario.

Use the following synthetic example:

A customer orders 200 laptops.

Available warehouse inventory: 120 laptops.

Required additional inventory: 80 laptops.

The original supplier is delayed beyond the customer's three-day deadline.

Alternative suppliers:

- Supplier A: ₹32,000 per unit, five-day lead time.
- Supplier B: ₹33,500 per unit, two-day lead time.
- Supplier C: ₹31,000 per unit, seven-day lead time.

The optimization engine must evaluate capacity, budget, delivery deadlines, existing inventory and any relevant transportation constraints.

If Supplier B is eligible, has sufficient capacity and can meet the complete delivery deadline within the available budget, the system should identify it as a feasible recovery option.

The procurement cost for 80 units at ₹33,500 is ₹26,80,000, excluding additional applicable costs.

The complete system must:

1. Detect the shortage.
2. Retrieve relevant database records.
3. Identify the supplier delay.
4. Determine affected orders.
5. Search alternative suppliers.
6. Compare quotations.
7. Run mathematical optimization.
8. Validate budget.
9. Simulate the plan.
10. Generate an explainable recovery proposal.
11. Display a digital twin.
12. Request human approval.
13. Resume the workflow after approval.
14. Create the purchase order.
15. Reserve available inventory.
16. Create a planned shipment.
17. Record notifications.
18. Verify transactions.
19. Update the disruption and order status appropriately.
20. Display execution history and audit logs.

The demonstration must also allow judges to change inventory, prices, supplier capacities, lead times and budget and rerun the workflow.

Do not hardcode Supplier B as the answer.

Changing input values must produce corresponding recalculated results.

---

## 42. Definition of done

The project is complete only when:

- Public pages are implemented.
- Registration and onboarding work.
- Role-based login works.
- Staff invitation workflows work.
- Frontend pages use real APIs.
- Business records persist in PostgreSQL.
- All mandatory business modules work.
- Nine coordinated agents are functional.
- All 50 mandatory tools are implemented and tested.
- Tool calls execute actual business services.
- Dynamic tool selection works.
- Optimization produces valid solver results.
- Digital twin uses real records or versioned snapshots.
- Simulations are isolated from live operations.
- Approval workflows cannot be bypassed.
- Authorized execution produces verifiable records.
- Duplicate execution is prevented.
- Inventory consistency is maintained.
- Event-driven workflows work.
- MCP integration respects security policies.
- Knowledge retrieval is tenant-scoped.
- Agent memory is persistent and governed.
- All 23 language locales are implemented and their tested coverage is reported.
- Translation failures are handled transparently.
- Loading and error states are implemented.
- Automated tests are executed.
- Security checks are executed.
- Benchmarks are generated from actual test runs.
- Documentation matches the implementation.
- Production builds succeed.
- Authorized deployments are verified.
- Remaining blockers and limitations are documented.

Do not claim completion based only on the existence of source files.

---

## 43. Strict development rules

Follow these requirements throughout development:

1. Do not build a chatbot-only application.
2. Do not create disconnected frontend and backend implementations.
3. Do not hardcode business outcomes.
4. Do not fabricate AI tool execution.
5. Do not fabricate benchmark results.
6. Do not expose unrestricted SQL execution to agents.
7. Do not expose secrets to the frontend or AI models.
8. Do not bypass approval requirements.
9. Do not silently ignore errors.
10. Do not implement nonfunctional buttons.
11. Do not leave unexplained TODO placeholders in core workflows.
12. Do not mark failed or skipped tests as passed.
13. Do not use misleading production-readiness claims.
14. Do not execute real financial commitments in demonstration mode.
15. Do not modify unrelated repositories or infrastructure.
16. Do not perform destructive database operations without authorization.
17. Do not overwrite existing implementation without inspecting it.
18. Do not repeatedly redesign completed modules without justification.
19. Do not stop at visual frontend completion.
20. Do not prioritize excessive features over reliable core workflows.
21. Do not claim multilingual quality without evaluation.
22. Do not automatically trust retrieved documents or LLM-generated calculations.
23. Do not allow tools to bypass organization isolation.
24. Do not claim external integrations are live when using demonstration adapters.
25. Do not claim that a recovery plan has executed successfully until independently verified.

---

## 44. AI development agent operating instructions

Before implementing anything:

1. Inspect the existing repository if present.
2. Identify existing files and infrastructure.
3. Review available tools and authorized integrations.
4. Verify the development environment.
5. Verify current dependency compatibility.
6. Create the implementation plan.
7. Create a milestone tracker.
8. Establish acceptance criteria.
9. Identify essential external configuration requirements.
10. Begin implementation.

For each milestone:

- Implement the required source code.
- Integrate frontend and backend.
- Add or update database migrations.
- Run applicable tests.
- Inspect actual failures.
- Fix discovered issues.
- Re-run verification.
- Update documentation.
- Record implementation evidence.
- Update the milestone tracker.

When encountering a blocker, continue with independent tasks where possible.

Ask for user input only when essential credentials, external permissions, irreversible operations or consequential architectural decisions genuinely require it.

Use available development tools rather than merely telling the user what commands to run.

Do not claim an operation was performed unless it was actually executed and verified.

Maintain a persistent project progress file containing:

- Completed milestones.
- In-progress milestones.
- Pending milestones.
- Implemented modules.
- Implemented tools.
- Database migration status.
- Test results.
- Known failures.
- External integration blockers.
- Deployment status.
- Next implementation steps.

At the end of each development session, report:

- Files created.
- Files modified.
- Features implemented.
- Tools implemented.
- Migrations executed.
- Tests executed.
- Tests passed.
- Tests failed.
- Tests skipped.
- Current blockers.
- Remaining work.
- Verified deployment status.

Continue from the recorded state in the next session instead of restarting the project.

---

## 45. Final instruction

Build SupplyMind AI as a real, integrated, tool-enabled enterprise software system.

The primary innovation must be the combination of:

- Autonomous multi-agent orchestration.
- Real executable business tools.
- Event-driven disruption detection.
- Deterministic mathematical optimization.
- Digital twin simulation.
- Human-governed action execution.
- Persistent workflow state.
- Transactional business operations.
- Explainable decisions.
- Verified execution.
- Custom MCP interoperability.
- Comprehensive multilingual accessibility.

The AI must not merely tell users what to do.

It must use authorized tools to investigate problems, produce validated plans, obtain necessary approvals, execute permitted actions and verify the resulting business state.

Begin with M01, establish the project foundation and then implement the milestones sequentially, preserving a working integrated application throughout development.

The final result must be a professionally designed, fully demonstrated, tested and honestly documented SupplyMind AI platform.