# SupplyMind AI — Deployment, backup and recovery runbook

## Deployment configuration

Frontend: https://supplymind-ai-hackathon-26-27.vercel.app/
Backend: https://supplymind-ai-hackathon-26-27.onrender.com/
Repository: gurvekartik6/supplymind-ai-hackathon-26-27, main branch.

Keep APP_ENV=hosted_demo until the production security gate is cleared. Configure the existing PostgreSQL connection privately in Render. Vercel uses SUPPLYMIND_BACKEND_URL pointing to the HTTPS backend. Do not expose database credentials or provider tokens through public frontend variables.

## Optional integrations

SMTP requires ENABLE_ACCOUNT_EMAIL, ACCOUNT_EMAIL_PROVIDER=smtp and the documented TLS SMTP settings. HTTPS account email uses ACCOUNT_EMAIL_PROVIDER=resend and RESEND_API_KEY; operational email additionally requires ENABLE_RESEND_OPERATIONS=true, RESEND_FROM and RESEND_WEBHOOK_SECRET. Enable REQUIRE_VERIFIED_EMAIL only after confirmed delivery and an account recovery review.

Hosted model calls require ENABLE_HOSTED_AI=true and ALLOW_HOSTED_AI_DATA=true, authorized external processing, HOSTED_LLM_API_KEY, HOSTED_LLM_MODEL and the corresponding HOSTED_EMBEDDING variables. The implemented hosted endpoint is OpenAI; usage may incur charges. The embedding dimension is 768. Do not mix vectors from different model identities. Local and deterministic operation remain available without external credentials.

Google OpenID Connect sign-in is implemented with authorization-code flow, state and nonce cookies, signed RS256 ID-token verification against Google's rotating JWKS, issuer/audience/expiry checks, verified-email linking, and a persisted provider subject in `auth_identities`. Set `ENABLE_GOOGLE_OIDC=true` and configure `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, and the exact HTTPS `GOOGLE_OAUTH_REDIRECT_URI` in the deployment secret store; register that callback URL in Google Cloud. Apply Alembic migration `0019_google_identity` before deploying this code. No Google access or refresh token is stored. Provider account setup, setting ENABLE_GOOGLE_OIDC=true after checking the actual client values, applying migration 0019, and live sign-in verification remain release checks.

## Database backup

Use a trusted workstation with compatible PostgreSQL client tools (including libpq supporting system certificate roots) and Python 3.12. Set BACKUP_DATABASE_URL through a private environment or secret manager. Prefer the direct, non-pooled connection. Set BACKUP_SSL_ROOT_CERT if a specific trusted CA bundle is required.

Run:
    
    python scripts/database_backup.py backup /secure/location/supplymind.dump

The utility creates a custom-format archive and a SHA-256 sidecar. It refuses to overwrite existing files. A readable archive is not proof of successful recovery. Move both files to encrypted access-controlled storage outside the repository. Backups contain sensitive data, including authentication records. Apply retention rules and restrict access. Do not commit backups or secrets.

## Recovery drill

Provision a separate PostgreSQL host and an empty database whose name ends in _restore_test. Ensure pgvector and compatible PostgreSQL versions are available. Set RESTORE_DATABASE_URL privately and retain BACKUP_DATABASE_URL to identify the source host. Confirm the isolated target:

    python scripts/database_backup.py restore /secure/location/supplymind.dump --confirm-target restore-host.example/supplymind_restore_test

The utility verifies the checksum and rejects a source-host restore. Never weaken these checks to restore to production. Compare table counts, migration revision and sample business invariants in the isolated restored database. Document elapsed recovery time and backup age. A real incident cutover requires a separately authorized recovery plan, preservation of the old database and controlled credential rotation.

## Operational diagnosis

Use /api/v1/health/ready and /api/v1/health/live as applicable; inspect the API routes for exact health paths. The authorized organization system-status endpoint includes pool utilization, worker heartbeat and pending event information. Correlate errors using X-Request-ID. Inspect Render logs and GitHub Actions without copying secrets into tickets.

For a cold start, allow the readiness request to finish. For a timed-out write, reconcile persisted state before retrying. For migration failures, stop the release; do not reset the live database. Preserve approval constraints, transaction boundaries and tenant isolation.

## Release gate

Record CI results, migration compatibility, provider delivery and recovery-drill results, security review, and user acceptance before considering public production activation. No runbook or passing CI alone certifies a production release. External purchasing, financial transfers and carrier booking remain disabled.

## Verification snapshot — 2026-12-28

- GitHub Actions run `52210851109` passed all six jobs on commit `bfd16503731b8a5e5a2a80edaf183da2085ae113`: SQLite, PostgreSQL 16, Windows regression, browser smoke, frontend build and dependency security.
- Render reports that commit live; application startup completed and the service returned HTTP 200 to its startup probes. This confirms a live pilot deployment, not production readiness.
- GitHub's combined status still reports a Vercel build-rate-limit failure. The connected Vercel project lookup did not return a matching project; do not claim Vercel is deployed until the project/account issue is resolved and a fresh deployment is green.
- The Render environment-variable name audit excludes linked environment groups and never reads values. Direct service keys did not include enablement/configuration keys for Google OIDC, Resend operations, Twilio, n8n, Sarvam or Exotel. Langfuse key names were present but ENABLE_LANGFUSE was not in the direct key list. Resend API key name was present but RESEND_FROM and RESEND_WEBHOOK_SECRET were not. Verify linked groups and set required values only in Render's secret settings.
- Do not enable external integrations merely by toggling flags. Each provider must have valid credentials, verified sender/callback URLs, consent controls and successful end-to-end tests.
- The production startup guard in `app/main.py` intentionally remains active. Remove it only after the independent security review, identity verification, rate-limit review and production PostgreSQL sign-off.
