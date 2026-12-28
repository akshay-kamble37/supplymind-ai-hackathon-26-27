# SupplyMind AI – feature verification plan

Run this only against an isolated demo organization and a disposable/test database.
Do not enable external sends until the provider account, sender identity, webhook
URL, consent flow and delivery callbacks have been verified.

## 1. Database and application baseline

1. Install `requirements-test.txt`.
2. Apply migrations: `alembic upgrade head`.
3. Confirm the schema revision is `0018_sales_outbox`.
4. Start the API and check `GET /api/v1/health/ready`.
5. Sign in, create/select a demo organization, and create one product, one
   warehouse, stock and at least one active supplier offer.

## 2. Persisted demand and inventory intelligence

Use the real SKU and warehouse ID created above. Import at least three
consecutive daily records, including zero-unit days where applicable.

```http
POST /api/v1/organizations/{org_id}/intelligence/sales-observations
Content-Type: application/json
x-supplymind-request: 1

{
  "source": "test_import",
  "rows": [
    {"sku": "SKU-100", "warehouse_id": "{warehouse_id}", "period": 20261201, "units": 12},
    {"sku": "SKU-100", "warehouse_id": "{warehouse_id}", "period": 20261202, "units": 0},
    {"sku": "SKU-100", "warehouse_id": "{warehouse_id}", "period": 20261203, "units": 18}
  ]
}
```

Verify:
- Re-importing the same SKU/warehouse/date updates the existing row.
- A SKU or warehouse from another organization is rejected.
- Invalid dates and duplicate keys in one request are rejected.
- `GET .../intelligence/forecast-from-records/SKU-100` returns a forecast
  with a persisted-observation source and backtest where sufficient history exists.
- `GET .../intelligence/inventory-from-records/SKU-100` returns stock cover,
  safety stock, reorder point and a bounded stockout indicator.
- Copilot/agent-team Inventory specialist output includes
  `forecast_sku_demand` and `calculate_inventory_policy` evidence.

Daily series are based on recorded calendar days. Missing days must be imported
as zero; the baseline does not infer missing dates or external causal drivers.

## 3. Outbox and n8n

1. Configure `N8N_WEBHOOK_URL`, `N8N_WEBHOOK_SECRET`,
   `PUBLIC_BASE_URL` and enable `ENABLE_N8N_WEBHOOKS=true`.
2. Generate a business event in the demo organization.
3. Confirm an outbox row is created in the same transaction.
4. Run the PostgreSQL worker and confirm a successful webhook is marked
   `DELIVERED`.
5. Force a temporary endpoint failure and confirm exponential retry timing,
   six-attempt terminal failure and idempotent callback behavior.
6. Send a callback with an invalid signature and confirm HTTP 401.

## 4. Twilio SMS / WhatsApp

1. Configure account SID, auth token, sender and HTTPS `PUBLIC_BASE_URL`.
2. Keep `ENABLE_TWILIO_MESSAGING=false` until the test sender is verified.
3. Record opt-in with `consent_confirmed=true`; queue a test message with
   `confirm_send=true` and a unique idempotency key.
4. Confirm a repeated key does not create another outbox row.
5. Confirm a non-consented or opted-out recipient is rejected.
6. Verify signed inbound STOP revokes consent, START only re-enables an
   unambiguous tenant mapping, and signed delivery callbacks update SENT to
   DELIVERED / FAILED.
7. Confirm no phone number or message body appears in audit logs or status UI.

Twilio message creation is not blindly retried after ambiguous failures, to
avoid duplicate messages. Such entries are marked FAILED for operator review.

## 5. Documents, spreadsheets and reporting

- Upload a text-based invoice/PO PDF under 10 MiB. Verify extracted suggestions,
  page bounds, content hash and human-verification warning.
- Upload a scanned PDF and verify the OCR limitation is clearly reported.
- Upload CSV and XLSX; verify missingness, duplicate detection, numeric
  statistics, supply-chain column suggestions and formula-safe CSV export.
- Generate the executive report and reconcile each KPI against tenant records.
- Verify all routes are tenant-scoped and role-restricted.

Full multi-sheet workbook joins, formula authoring/evaluation, pivot tables and
XLSX export are not yet part of this implementation.

## 6. Provider account verification

- Gemini: verify the configured model and actual account entitlement; test
  timeout, rate-limit, invalid-key and fallback behavior.
- Langfuse: verify traces appear for agent runs and intelligence APIs; current
  tracing does not yet cover every individual LangGraph node/tool.
- Sarvam: test translation and Bulbul speech with explicit external-processing
  consent and each enabled language/speaker.
- Exotel: use a test destination with recipient consent and explicit call
  confirmation; verify provider status callbacks before any live rollout.
- Resend: verify sender domain, test delivery and bounce/complaint webhooks.
- n8n: verify signature, retry, callback and duplicate delivery behavior.
- Twilio: complete the consent and callback sequence above.

## 7. Release gates

- SQLite and PostgreSQL migrations: upgrade, downgrade and re-upgrade.
- Full pytest suite, Windows local setup, frontend build and Playwright browser
  smoke test must all pass on the same main commit.
- Review tenant isolation, webhook signature handling, PII retention, rate
  limits, role permissions, secrets and dependency audit.
- Verify Render/Vercel deployment and health endpoints after migration.
- Keep the production startup guard enabled until all release gates and the
  security review are complete.


## Extended intelligence and integration checks

- [ ] Upload a multi-sheet XLSX with shared SKU columns; profile every sheet.
- [ ] Join two worksheets using a left and inner join; verify duplicate keys
      preserve one-to-many matches and the 50,000-row cap is enforced.
- [ ] Run a grouped count/sum pivot summary and download a values-only XLSX.
- [ ] Upload a scanned PDF with local OCR disabled; verify it does not claim
      OCR output. Enable local OCR only on a host with Tesseract and verify
      image extraction, language coverage and manual review.
- [ ] Reconcile a known invoice total against an organization-scoped purchase
      record; test matched, variance and cross-tenant not-found cases.
- [ ] Configure Resend webhook signing secret; verify delivered, bounced,
      complained, replayed, malformed and unmatched events.
- [ ] Configure Exotel HTTPS StatusCallback and verify answered/terminal
      events are authenticated, deduplicated and visible in call history.
- [ ] Configure Exotel AgentStream WSS and Sarvam Saaras/Bulbul credentials;
      verify start/media/stop, multilingual transcripts, spoken replies,
      barge-in clear, missing credentials and call disconnect.
- [ ] Verify Langfuse records model/provider metadata and outcome without
      storing prompt, transcript, audio or response content.
- [ ] Keep production mode disabled until security review, provider live tests,
      browser checks and PostgreSQL migration/test gates are green.

## New implementation acceptance cases (added; run during the verification phase)

### Full registered tool contract sweep

- Seed one disposable tenant and order.
- Invoke every `REGISTRY` read tool through `run_read_tool`; validate each returned object with its matching `OUTPUT_MODELS` schema.
- Confirm all 50 original mandatory tool names resolve to either a read-only registry entry or an explicitly governed action handler.
- For each action, validate strict input schema, role matrix, tenant ownership, demo-only restrictions, approval state, idempotency and audit behavior. Never enable external purchase, payment or carrier commitments during the sweep.

### Durable model-assisted agent checkpoints

- Start `POST /api/v1/organizations/{org_id}/agent-team/jobs`; expect a tenant-scoped AgentRun and a server-only native LangGraph checkpoint.
- Call `POST /api/v1/organizations/{org_id}/agent-runs/{run_id}/resume` until the report node completes. Each call advances one specialist/report node and commits a checkpoint.
- Confirm checkpoint data is not returned by the API serializer, while `checkpoint_available`, completed specialists, trace references and progress remain visible.
- Change any source business record between steps; the run must become `STALE` rather than combining old and new evidence.
- Revoke the original requester's planning role or verified-email status (when enforced); resume must stop.
- Force a transient node failure; only the last persisted checkpoint may be resumed, with no more than two manual retries.
- Confirm approval creation uses the base business snapshot fingerprint and requires all recovery evidence tools to have completed.

### Google OpenID Connect

- Configure `ENABLE_GOOGLE_OIDC=true`, Google client ID/secret, and the exact HTTPS callback URI; apply Alembic revision `0019_google_identity`.
- Verify state, S256 PKCE, nonce, RS256 signature, issuer, audience, expiry and verified-email requirements.
- Verify an existing verified-email account is linked to one Google subject and that a subject cannot link to multiple SupplyMind accounts.
- Verify the session cookie is HttpOnly, Secure in hosted mode, and SameSite=Lax only for the federated callback; local login remains SameSite=Strict.
- Verify no access/refresh token or OAuth secret is persisted or logged.

### 23-language translation API

- With explicit external-processing consent and Sarvam enabled, exercise `sarvam-translate:v1` across every locale code in `SARVAM_TRANSLATION_LANGUAGES`, including Bodo, Kashmiri, Manipuri and Santali.
- Confirm the application's Odia `or-IN` maps to Sarvam text-translation `od-IN`, unsupported pairs are rejected, and text limits are enforced.
- Native-speaker review of translated copy and complete static UI label coverage remain separate sign-off tasks.

- Exercise `POST /api/v1/organizations/{org_id}/localization/ui-catalog` with and without `allow_external_processing`; only admin/manager may request it. Confirm the endpoint sends only the fixed label catalogue, validates every marker, returns all translated labels, and never includes tenant business records.
- In the Next.js workspace, select each target locale, click the explicit Sarvam UI-translation action, reload the browser and confirm cached translations are applied to navigation, common controls, workspace descriptions and the application subtitle. Verify untranslated page-specific hints/errors remain visibly English rather than being represented as reviewed translations.
