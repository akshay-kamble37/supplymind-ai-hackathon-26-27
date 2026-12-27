# SupplyMind integrations and data workspace

## Spreadsheet workspace

`app.spreadsheet_intelligence` provides bounded CSV/XLSX loading, basic schema inference, duplicate/missing-value profiling, supply-chain column suggestions and empty-row cleaning. Uploads are limited to 8 MiB, 50,000 data rows and 250 columns. XLSX formulas are never evaluated; cached values are read only. Macro-enabled formats are not accepted. The API route must enforce authenticated organization membership, file content limits and malware/content policy before passing bytes to this module.

## Supplier intelligence

`app.supplier_intelligence` calculates an observation-based scorecard from actual/promise lead-time observations and inspection counts. It does not predict supplier performance or verify records.

## Provider integration safety

`app.provider_integrations` supplies opt-in Resend email, Twilio messaging and n8n webhook adapters plus integration readiness reporting and HMAC verification. All sends require an explicit `approved=True` argument and a separate environment activation flag. The calling application must enforce tenant RBAC, user consent/opt-out, approved templates, rate limits, idempotency, audit persistence and approval separation before calling these functions.

The status report intentionally does not equate a configured API key with a healthy provider connection. It reports configuration/activation only.

## Still requiring provider-specific completion

- **Sarvam:** account-specific API endpoint/model and current Bulbul TTS contract must be confirmed before implementation; do not hard-code a potentially retired model.
- **Exotel:** account region, applet/flow and API contract are required before enabling calls.
- **Langfuse:** project endpoint and current SDK/API contract are required for trace ingestion; do not report traces until verified.
- **n8n:** inbound callbacks need a separate authenticated route and replay/idempotency persistence before accepting workflow results.
- **Twilio:** configure WhatsApp sender/template approval separately from SMS; implement opt-in and STOP handling before production.
- **Resend:** configure a verified sending domain and webhook signature verification before operational use.

## Release boundary

No production release is enabled by these modules. The existing production guard remains in place. Integrations are not called automatically and no external supplier order, carrier booking, payment, email or message is executed by an agent without application-level approval.
