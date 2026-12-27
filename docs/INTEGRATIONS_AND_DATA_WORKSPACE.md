# SupplyMind intelligence workspace and integrations

## Tenant-scoped intelligence APIs

The authenticated organization API now exposes:
- `POST /intelligence/forecast`: deterministic moving-average baselines, optional seasonal-naive baseline, rolling-origin backtest and error metrics.
- `POST /intelligence/inventory-policy`: safety stock, reorder point, inventory cover, simple cover-vs-lead-time risk and optional EOQ.
- `POST /intelligence/spreadsheet/csv` and `POST /intelligence/spreadsheet/profile`: bounded CSV ingestion or JSON rows, missing/duplicate profiling, column suggestions and a cleaning preview.
- `POST /intelligence/supplier-scorecard`: observed on-time delivery and inspection defect metrics.
- `POST /intelligence/abc-xyz`: annual consumption value and demand-variability segmentation.
- `GET /intelligence/history`: recent persisted calculation audit records.
- `GET /intelligence/providers`: credential/configuration readiness only, not a live health check.

The linked Intelligence Workspace is available at `/static/intelligence.html`. It uses the existing session cookie and selected organization scope. CSV is supported in the browser UI; XLSX parsing remains available as a bounded service function but is not yet wired to a browser upload route. Spreadsheet inputs are limited by the parser to 8 MiB, 50,000 data rows and 250 columns. XLSX formulas are not evaluated and macros are rejected.

## Integrations

- **Resend:** guarded email adapter remains available for server-side orchestration. Verified sender and API key are required.
- **Twilio:** guarded Messaging API adapter supports SMS and WhatsApp address/sender formatting. Configure the approved WhatsApp sender and templates separately; consent and STOP/opt-out handling remain application responsibilities.
- **n8n:** HTTPS signed webhook dispatch and HMAC verification are implemented. Durable callback processing, replay protection and outbox retries are not yet wired.
- **Sarvam:** explicit-consent translation through Mayura v1 and speech generation through Bulbul v4 Flash are implemented. Supported TTS languages are English (India), Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi and Odia. The browser UI requires a separate confirmation before external processing.
- **Exotel:** guarded outbound connect API adapter is implemented for Mumbai and Singapore API hosts. The API route is admin-only and requires explicit call confirmation and recipient consent. No recording is enabled. A working account, ExoPhone and provider-side verification are required.
- **Langfuse:** optional Python SDK v5 tracing is wired for intelligence operations. Inputs are minimized to operational metadata; raw demand series, spreadsheet rows, message content, phone numbers and provider credentials are not sent to traces. Configure the correct region URL and keys.

All external credentials must be configured privately in the deployment secret store. Feature flags default to false. Provider readiness means configuration completeness and activation only, not successful authentication or service health.

## Model provider

Gemini inference remains controlled by the existing hosted-inference consent flags. Configure `AI_PROVIDER=gemini`, `ENABLE_HOSTED_AI=true`, `ALLOW_HOSTED_AI_DATA=true`, `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-3.5-flash-lite` only after confirming the model is enabled for the project and the owner explicitly permits sending workspace data to Google. The adapter uses the Google Gen AI SDK; add/install its dependency as part of deployment configuration before enabling it.

## Remaining release gates

- Persist normalized demand history and connect forecast APIs to tenant SKU/warehouse time series instead of caller-supplied sample values.
- Connect forecasting and inventory services to the LangGraph specialist agents and tool execution context.
- Add XLSX browser upload/export, durable import records and malware scanning.
- Add a transactional outbox, idempotent provider callbacks, delivery status, retry/dead-letter handling and opt-out storage.
- Add Langfuse traces to all agent-team runs and tool nodes, not only the intelligence API operations.
- Complete PostgreSQL migration coverage, provider account tests, browser/E2E tests, security review and deployment smoke tests.
- Keep the existing production startup guard until all release gates pass.
