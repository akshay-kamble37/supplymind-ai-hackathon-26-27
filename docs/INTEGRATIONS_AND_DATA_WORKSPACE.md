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

The linked Intelligence Workspace is available at `/static/intelligence.html`. It uses the existing session cookie and selected organization scope. CSV and XLSX are supported in the browser UI, with a formula-injection-safe cleaned CSV export. Spreadsheet inputs are limited by the parser to 8 MiB, 50,000 data rows and 250 columns. XLSX formulas are not evaluated and macros are rejected.

## Integrations

- **Resend:** guarded email adapter remains available for server-side orchestration. Verified sender and API key are required.
- **Twilio:** guarded Messaging API adapter supports SMS and WhatsApp address/sender formatting. Configure the approved WhatsApp sender and templates separately; consent and STOP/opt-out handling remain application responsibilities.
- **n8n:** HTTPS signed webhook dispatch and HMAC verification are implemented. Durable callback processing, replay protection and outbox retries are not yet wired.
- **Sarvam:** explicit-consent text translation uses `sarvam-translate:v1` by default (formal style, all 22 scheduled Indian languages plus English) with optional Mayura v1 for its 11-language conversational subset. The API validates the selected source/target codes and maps the application's Odia `or-IN` locale to Sarvam text-translation `od-IN`. Speech generation remains Bulbul v4 Flash and is limited to its supported speech languages. Translation and speech require explicit external-processing confirmation; translation does not imply native-speaker review.
- **Exotel:** guarded outbound connect API adapter is implemented for Mumbai and Singapore API hosts. The API route is admin-only and requires explicit call confirmation and recipient consent. No recording is enabled. A working account, ExoPhone and provider-side verification are required.
- **Langfuse:** optional Python SDK v5 tracing is wired for intelligence operations. Inputs are minimized to operational metadata; raw demand series, spreadsheet rows, message content, phone numbers and provider credentials are not sent to traces. Configure the correct region URL and keys.

All external credentials must be configured privately in the deployment secret store. Feature flags default to false. Provider readiness means configuration completeness and activation only, not successful authentication or service health.

## Model provider

Gemini inference remains controlled by the existing hosted-inference consent flags. Configure `AI_PROVIDER=gemini`, `ENABLE_HOSTED_AI=true`, `ALLOW_HOSTED_AI_DATA=true`, `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-3.5-flash-lite` only after confirming the model is enabled for the project and the owner explicitly permits sending workspace data to Google. The Google Gen AI SDK is included in requirements; redeploy dependencies before enabling hosted Gemini.

## Remaining release gates

- Persist normalized demand history and connect forecast APIs to tenant SKU/warehouse time series instead of caller-supplied sample values.
- Connect caller-supplied forecast history to tenant SKU/warehouse sales records and expose forecasts as first-class specialist tools in LangGraph.
- Add durable spreadsheet import records, formula-aware export policy and malware scanning.
- Add a transactional outbox, idempotent provider callbacks, delivery status, retry/dead-letter handling and opt-out storage.
- Add Langfuse traces to all agent-team runs and tool nodes, not only the intelligence API operations.
- Complete PostgreSQL migration coverage, provider account tests, browser/E2E tests, security review and deployment smoke tests.
- Keep the existing production startup guard until all release gates pass.


## Persisted sales intelligence and operational reporting

The tenant sales ledger is now backed by `sales_observations` with a unique
organization/SKU/warehouse/calendar-day key. Import rows through
`POST /api/v1/organizations/{org_id}/intelligence/sales-observations`.
The period is an integer in YYYYMMDD form. Import explicit zero-unit days;
otherwise the baseline forecast treats each stored observation as the next
consecutive day. The endpoint validates SKU and warehouse ownership and
upserts an existing day rather than duplicating it.

Use `GET .../intelligence/forecast-from-records/{sku}` for forecast and
rolling backtest based on persisted observations, optionally scoped to a
warehouse. Use `GET .../intelligence/inventory-from-records/{sku}` for stock
cover, safety stock, reorder point and stockout indicator from recorded sales,
current stock and active supplier lead-time offers. The Inventory specialist
now has the corresponding read-only LangGraph tools
`forecast_sku_demand` and `calculate_inventory_policy`.

## Transactional integration outbox

Domain-event-producing audit actions now add a privacy-minimized n8n outbox
envelope in the same database transaction. The PostgreSQL worker dispatches
due n8n entries only when `ENABLE_N8N_WEBHOOKS=true`; transient failures use
bounded exponential backoff and six-attempt dead-letter status. Callback
`POST /api/v1/integrations/n8n/callback` requires the configured HMAC signature
and accepts repeated success callbacks idempotently.

Twilio messaging has tenant-scoped SMS/WhatsApp consent records. Opt-in requires
an explicit consent confirmation; an opt-out immediately blocks subsequent
queue requests. Send requests require admin/manager authorization, an explicit
confirmation flag and a unique idempotency key, then enter the durable outbox.
Twilio messages are not blindly retried after an ambiguous network failure,
because that could send a duplicate message; such cases are marked failed for
operator review. Configure the sender to match the selected channel.

## Document and executive intelligence

`POST .../intelligence/documents/pdf` accepts a bounded PDF body and
`X-Filename` header. It extracts the text layer and suggests invoice, purchase
order or quotation fields. It does not OCR scanned images, validate tax or
financial amounts, or execute a transaction. `GET .../intelligence/executive-report`
returns deterministic KPIs and shortage attention items from persisted tenant
records. Spreadsheet profiling now includes numeric mean, median, population
standard deviation and frequent values alongside missingness and duplicates.

## Database migration

The new `0018_sales_outbox` migration adds sales observations, integration
outbox and communication-consent tables. Hosted readiness now requires
`0018_sales_outbox`; apply the migration before deploying this revision.


## Operational communication endpoints

- `POST /api/v1/organizations/{org_id}/communications/consent` stores a
  tenant-scoped hashed recipient reference. Opt-in requires
  `consent_confirmed=true`; opt-out does not.
- `POST /api/v1/organizations/{org_id}/communications/messages` queues an
  SMS/WhatsApp message only when the matching consent is active. Admin/manager
  permission, `confirm_send=true`, and a unique idempotency key are required.
- `GET /api/v1/organizations/{org_id}/communications/outbox` returns delivery
  state without exposing phone numbers or message bodies.
- Twilio inbound and delivery webhooks are signature-verified using
  `TWILIO_AUTH_TOKEN` and the exact public URL. Set `PUBLIC_BASE_URL` to the
  public HTTPS backend origin. STOP-family keywords revoke every matching
  tenant consent; START-family keywords re-enable only an unambiguous matching
  tenant record.
- Provider acceptance is recorded as `SENT`; only the signed delivery callback
  advances it to `DELIVERED`. Ambiguous Twilio API failures are not retried
  automatically to avoid duplicate customer messages.

## Current analysis limitations

PDF extraction reads embedded text only; it is not OCR and does not validate
invoice totals, tax treatment or purchase-order reconciliation. Spreadsheet
analysis includes descriptive statistics, frequent values, missingness,
duplicate detection and CSV-safe cleaning export. Full multi-sheet workbook
joins, formula authoring/evaluation, pivot-table creation and XLSX export are
not yet implemented. Executive reporting is deterministic and based on
available tenant records; it is not a financial ledger or external-data feed.


## Dependency security note

The PDF parser is constrained to patched pypdf 7.2+ to address the reported
CMap memory-exhaustion advisory. The current ReportLab dependency tree resolves
Pillow 13.0.0; the current Pillow advisory concerns a crash path requiring
ImageMath integer division/modulo on crafted image data. SupplyMind does not
call Pillow ImageMath. CI therefore has a narrowly scoped ignore for
CVE-2026-137940 only, with all other backend findings still failing the audit.
Remove this exception as soon as a patched Pillow release is available and
the dependency tree resolves it. This is a documented residual dependency risk,
not a claim that the package is patched.


## Multi-sheet Excel and operational email additions

The XLSX workbook endpoint profiles up to 20 worksheets per workbook using
read-only, cached-value mode. It never evaluates formulas or macros. The
cleaned workbook export writes values only, applies spreadsheet-formula
injection protection to text cells, and is bounded by the row, column, cell
and file-size limits. The workspace exports the selected worksheet's cleaned
preview; per-sheet previews remain available in the API response.

Operational email is now queued through the same durable outbox using the
Resend destination. Only admin/manager users can queue an email, an explicit
confirmation and unique idempotency key are required, and the message is
escaped as plain text before HTML wrapping. The worker dispatches only when
`ENABLE_RESEND_OPERATIONS=true` and the Resend API key and verified sender
are configured. Provider acceptance is recorded as SENT, not DELIVERED;
delivery/bounce webhook ingestion and suppression-list synchronization remain
release gates. Do not enable live email until the sender domain and webhook
configuration have been verified.


Executive reporting now also has a tenant-scoped PDF export endpoint. The PDF
contains the same operational KPI snapshot, aggregate shortage attention list
and explicit calculation limitations as the JSON report. It is an operational
brief, not a statutory financial statement.


## Document OCR and invoice reconciliation

The PDF endpoint accepts an explicit `X-Enable-OCR: true` request flag.
OCR runs only when `ENABLE_LOCAL_OCR=true` is also configured and the host
has the Tesseract binary plus Pillow and pytesseract installed. It extracts
embedded PDF images locally; it does not send document content to a hosted OCR
service. OCR output is a suggestion and must be reviewed. If these prerequisites
are absent, the endpoint returns a clear validation/service error rather than
pretending OCR succeeded.

The invoice reconciliation endpoint compares a user-entered invoice total
(in paise) against one organization-scoped persisted purchase record. Optional
line items are checked against that purchase's product SKU, aggregate quantity
and unit price. It returns the variance, tolerance, line checks and a MATCHED
or REVIEW_REQUIRED status. It does not validate tax lines, supplier identity,
goods receipts or payment status, and it never posts accounting or purchasing
changes.

## Exotel and Resend callbacks

Exotel outbound calls now request answered and terminal StatusCallback events.
The callback URL contains a per-call random bearer token; only its SHA-256 hash
is stored with the call-start audit record. Callback events are matched to that
call, deduplicated by call/status and stored as audit events. Configure
`PUBLIC_BASE_URL` to the public HTTPS deployment URL. The callback is not
claimed to be cryptographically signed by Exotel; its per-call URL token is
the application-level verification mechanism. Exotel documents StatusCallback,
CallSid and terminal status values in its [webhook documentation](https://developer.exotel.com/docs/references/webhooks/).

Resend webhooks use Svix v1 signature verification, including timestamp
replay bounds. Delivery events transition matching outbox messages from SENT
to DELIVERED; bounce and complaint events mark them FAILED. Configure
`RESEND_WEBHOOK_SECRET` from the Resend webhook endpoint secret. Provider
delivery callbacks must be configured before enabling live operational email.

LLM request spans now record provider/model, endpoint, prompt character count
and outcome only. Prompt and response content are deliberately excluded.


The Excel Copilot also supports bounded one-to-many left/inner joins between
two worksheets (maximum 50,000 result rows) and deterministic grouped pivot
summaries (count plus optional numeric sum). These are generated summaries,
not executable Excel formulas or native pivot-table objects. Formula cells
remain cached-value-only and are never evaluated. The Digital Twin and
standalone scenario simulation items have been removed from promoted
navigation; existing backend modules have not been deleted.


## Exotel multilingual voice agent

A separate consent-gated voice-agent route now uses Exotel's bidirectional
Connect Voice AI stream. It requires separate recipient call consent, explicit
approval to place the call, explicit consent for Sarvam to process audio, and
separate consent plus the `ALLOW_HOSTED_AI_DATA=true` setting if a hosted LLM
will process the transcript. The backend authenticates each WebSocket with a
per-call random token, forwards in-memory 8 kHz PCM frames to Sarvam Saaras v4
realtime STT, passes final transcripts to the configured SupplyMind model,
and streams Bulbul v4 Flash linear16 audio back to Exotel. It supports
interruption handling via Exotel clear messages and Sarvam VAD events.
Audio/transcripts are not persisted. Recording is explicitly disabled.

Required configuration: `ENABLE_EXOTEL=true`, `ENABLE_SARVAM=true`,
`EXOTEL_ACCOUNT_SID`, `EXOTEL_API_KEY`, `EXOTEL_API_TOKEN`,
`EXOTEL_CALLER_ID`, `SARVAM_API_KEY`, `SARVAM_VOICE_SPEAKER`,
`PUBLIC_BASE_URL` (public HTTPS), plus a hosted or local LLM enabled for
natural-language responses. Choose a Bulbul speaker valid for the selected
language. Unsupported TTS languages fall back to English; the STT language
may be set to `auto` or a supported Indian language. Real call and streaming
verification requires valid provider accounts and a reachable WSS deployment.

The implementation follows Exotel's documented bidirectional media protocol
and 8 kHz linear16 audio framing, and Sarvam's realtime Saaras and Bulbul
streaming message contracts. See [Exotel Connect Voice AI API](https://docs.exotel.com/exotel-agentstream/connect-voice-ai-api) and [Exotel WebSocket protocol](https://docs.exotel.com/exotel-agentstream/voicebot-applet),
[Sarvam realtime STT](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/realtime-streaming)
and [Sarvam streaming TTS](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/streaming-api/web-socket).


Formula-enabled XLSX export now supports a strict server-side whitelist of
SUM, AVERAGE, MIN, MAX, COUNT, COUNTA and ROUND formulas. References and
formula target cells must stay within the bounded exported data range, and
text cells retain formula-injection protection. Formulas are written as
formulas and recalculated by Excel-compatible software when opened; SupplyMind
does not execute or evaluate formulas on the server.


Resend hard bounces and complaints are also placed on an organization-scoped
hashed-recipient suppression list. Subsequent email queue requests for those
recipients are rejected, preventing accidental repeat sends.


Twilio STOP-family keywords now revoke matching channel consent across the
organization records and cancel still-pending outbox messages for that
recipient/channel. START-family keywords only restore consent when the sender
maps to one unambiguous consent record; previously queued messages are not
replayed automatically.


Voice-agent LLM responses receive only tenant-scoped aggregate counts for
products, available stock units, open orders, active shipments and open
disruptions. No customer names, supplier contacts, item-level records, call
audio or transcripts are stored. The assistant is informational and cannot
perform or claim business writes over the phone.


n8n outbox events now remain in SENT after the webhook accepts the trigger.
Only a valid HMAC-signed completion callback transitions them to DELIVERED;
a signed failure callback transitions them to FAILED. Callback execution IDs
must match the execution reference returned by n8n, and repeated callbacks are
idempotent. This separates workflow acceptance from workflow completion.


LangGraph observability now covers manager agent selection, every specialist
node, and final manager reporting, in addition to the top-level agent trace,
LLM request spans and individual business-tool spans. Inputs/outputs contain
only routing metadata, counts and status; user prompts, transcripts and
business record contents are excluded from Langfuse.

### On-demand frontend UI localization

The Next.js account/workspace header exposes an admin/manager action to translate the fixed UI label catalogue into the selected locale. It calls `POST /api/v1/organizations/{org_id}/localization/ui-catalog` with explicit external-processing consent. The endpoint sends only the allowlisted static UI labels—not organization records, orders, supplier data, or conversations—to Sarvam Translate, batches labels with stable markers, caches results server-side and the browser caches the returned label map locally. The catalogue covers the primary navigation, common record labels, actions, statuses, account controls, the main workspace descriptions and application subtitle. The result is machine-translated draft copy; additional page-specific form hints/errors and native-speaker review remain outstanding. Users can leave the static English fallback in place by not selecting the translation action.
