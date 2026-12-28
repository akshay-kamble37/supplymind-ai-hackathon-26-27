# SupplyMind AI

Supply-chain planning, operational management and governed internal recovery execution. FastAPI, Next.js, SQLAlchemy, Alembic, LangGraph, CP-SAT, SimPy, optional local model and read-only MCP. The application is under active development. External supplier dispatch, financial transfers and carrier booking are disabled; public production startup remains guarded.

## Run on Windows (localhost)

Prerequisites: Git, Python 3.12 (including the `py` launcher), Node.js 22 LTS, and npm. No cloud credentials are required for the default local setup. Install dependencies from their normal registries; use a private workspace.

```powershell
git clone https://github.com/gurvekartik6/supplymind-ai-hackathon-26-27.git
cd supplymind-ai-hackathon-26-27
powershell -NoProfile -File scripts/setup-local.ps1
```

Terminal 1, from the repository root:

```powershell
powershell -NoProfile -File scripts/start-backend.ps1
```

Terminal 2, from the same root:

```powershell
powershell -NoProfile -File scripts/start-frontend.ps1
```

Open http://127.0.0.1:3000/ (Next.js workspace). The built-in FastAPI workspace is at http://127.0.0.1:8000/. API documentation: http://127.0.0.1:8000/docs. Readiness: http://127.0.0.1:8000/api/v1/health/ready. Both interfaces connect to the same local database. Use the same hostname consistently. Stop each server with Ctrl+C. To update an existing clone use `git pull --ff-only origin main` after reviewing local changes, then repeat setup.

If your organization restricts execution of scripts, use the manual commands below or ask your administrator; do not disable system security controls.

## Manual start (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
New-Item -ItemType Directory -Force .local | Out-Null
$env:APP_ENV='development'
$env:RENDER='false'
$env:DATABASE_URL = & .\.venv\Scripts\python.exe -m app.local_database
if ($LASTEXITCODE -ne 0) { throw 'Select or review your existing database before continuing.' }
$env:ENABLE_LOCAL_MODEL='false'
$env:ENABLE_ACCOUNT_EMAIL='false'
$env:REQUIRE_VERIFIED_EMAIL='false'
$env:ENABLE_HOSTED_MCP='false'
$env:ENABLE_EMBEDDED_WORKER='false'
 .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd frontend
$env:SUPPLYMIND_BACKEND_URL='http://127.0.0.1:8000'
npm.cmd install
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
```

Linux/macOS: use Python 3.12's `python3.12 -m venv .venv`, `.venv/bin/python`, `mkdir -p .local`, shell `export` for the same environment settings, and `npm` instead of `npm.cmd`. Keep both servers on loopback.

## Local database and integrations

New installations use `.local/supplymind.db`. Existing installations with only the older root `supplymind.db` keep using that file. If both exist, the launcher stops without changing either: select the correct one using `powershell -NoProfile -File scripts/start-backend.ps1 -DatabaseFile supplymind.db` or `-DatabaseFile .local/supplymind.db`. The launcher migrates versioned databases without deleting records; an unversioned database made by earlier create-all instructions is reused only if it already contains all required tables and columns. Older incomplete schemas require a reviewed upgrade, not a reset. Back up before updating existing databases. Do not use the hosted Neon connection for local testing. For PostgreSQL features, create a dedicated local PostgreSQL database named `supplymind_local` with pgvector available and set `SUPPLYMIND_LOCAL_DATABASE_URL` privately in your terminal. Then run `scripts/start-backend.ps1 -UseLocalPostgres` (using PowerShell). Add `-EnableWorker` only with this local PostgreSQL configuration. `-EnableMcp` enables the scoped read-only endpoint. See [MCP guide](docs/MCP.md).

Google OpenID Connect sign-in is implemented but remains opt-in until Google Cloud credentials are configured. Set `ENABLE_GOOGLE_OIDC=true`, `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, and `GOOGLE_OAUTH_REDIRECT_URI` in the server environment, register the exact callback URL, and apply migrations through `0019_google_identity`. Local email/password registration and optional SMTP/Resend account verification remain available. See the [operations runbook](docs/OPERATIONS.md) for identity and secret handling.\n\nThe default agent routing is deterministic. For an already running compatible local inference service, set `LOCAL_MODEL_URL` (loopback only), `LOCAL_CHAT_MODEL`, and optionally `LOCAL_EMBEDDING_MODEL` (768 dimensions), then start the backend with `-EnableLocalModel`. Semantic indexing/retrieval requires PostgreSQL and pgvector. Actual inference availability is not guaranteed by these settings. Account email is disabled by the local launcher. The backend supports optional TLS SMTP and HTTPS Resend delivery. Hosted AI is opt-in, may incur charges, and requires separate authorization to send workspace data. See the [operations runbook](docs/OPERATIONS.md).

## First-time business workflow

Register an account with an email reserved for your local test and a unique password of at least 12 characters. Create an organization, set its approved internal budget, then enter product catalog, warehouses, stock, suppliers, quotations, customers and customer orders. Add a transport provider for integrated planning. Invite a second account with Finance permissions, using a separate browser profile. Run Planning, request approval, approve with the second account, execute with the original authorized account and verify the resulting records. No sample data is automatically inserted; fixture APIs exist only for local automated testing.

## Intelligence workspace and optional integrations

The FastAPI intelligence workspace includes persisted demand/inventory analysis,
multi-sheet Excel profiling, bounded worksheet joins and pivot summaries,
formula-safe XLSX exports, PDF field extraction with opt-in local Tesseract OCR,
invoice-to-purchase reconciliation, and tenant-scoped executive PDF reports.
Formula cells are never evaluated by the backend; invoice/document suggestions
require human review.

Optional provider workflows include Resend operational email with signed
delivery/bounce callbacks and suppression, Twilio SMS/WhatsApp with explicit
consent and STOP cancellation, n8n signed completion callbacks, and an Exotel
multilingual voice agent using Sarvam streaming speech recognition and speech
generation. The voice agent is read-only, requires recipient and external
processing consent, and does not record calls. Langfuse traces routing,
specialist, reporting, tool and LLM execution metadata without prompts or
transcripts. Provider credentials must be configured privately; no live
provider account is assumed or required for local development.

The Digital Twin and standalone scenario simulation are not promoted in the
workspace navigation. Existing backend code is retained but is not a release
feature. See [integration and data workspace guide](docs/INTEGRATIONS_AND_DATA_WORKSPACE.md)
and [feature test plan](docs/FEATURE_TEST_PLAN.md).

## Test safely

```powershell
.\.venv\Scripts\python.exe -m pytest -q
node --check app/static/app.js
```

The test suite creates disposable SQLite data by default and disables inherited optional integrations. The PostgreSQL CI job uses a separate disposable local `supplymind_test` database. For the optional browser suite use the following from the root, with both application ports 8765 and 8766 free:

```powershell
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
Push-Location frontend
$env:SUPPLYMIND_BACKEND_URL='http://127.0.0.1:8765'
npm.cmd run build
Pop-Location
.\.venv\Scripts\python.exe tests/browser_smoke.py
```

The browser suite starts its own servers and uses disposable data. Rebuild the frontend for port 8000 before using `npm run start` for manual local use, or use the development launcher. Never run migration downgrade commands against your business database.

## Troubleshooting

- Missing modules: rerun setup using Python 3.12 and the full requirements.
- Frontend cannot reach API: check the readiness URL and the backend terminal. The local frontend must target port 8000.
- Port already used: stop the conflicting local process or use matched backend/frontend port settings.
- Existing account cannot sign in: verify which local database the backend launcher selected. The older root database and the newer .local database are distinct. Do not delete either, reset passwords unnecessarily or register a duplicate account. Accounts registered on hosted Neon are not automatically present in local SQLite. Use one localhost hostname and allow session cookies. A 401 indicates credentials/session failure; 429 means temporarily rate limited; a database 503 is a service error, not a wrong password.
- Migration failure: save the database and error; do not reset or delete it.
- Model unavailable: confirm the local inference service and model names; the deterministic fallback is clearly identified.

## Project scope and release gates

[Architecture](docs/ARCHITECTURE.md) · [Original requirements](docs/original-requirements.md) · [Tool audit](docs/TOOL_AUDIT.md) · [Implementation progress](docs/PROGRESS.md) · [Local review checklist](docs/LOCAL_REVIEW.md)

The implementation includes governed purchase/receipt/cancellation workflows, single-order integrated procurement and transport optimization, scoped tools and worker checkpointing. Full multilingual coverage, live model and embedding runtime, multi-order transport execution, verified email delivery, continuous worker operation and production security clearance are not established. CI success does not certify every workflow or production readiness.

## Operating and recovery guides

- [User and administrator guide](docs/USER_GUIDE.md)
- [Deployment and recovery runbook](docs/OPERATIONS.md)
- [Architecture and workflow diagrams](docs/ARCHITECTURE.md)

The hosted model and email adapters have been added to source. Credentials, provider activation, recovery drills and production review are separate requirements.


## Intelligence workspace

The authenticated application includes a tenant-scoped intelligence workspace at `/static/intelligence.html`. It provides persisted SKU/warehouse sales imports, forecast baselines and backtesting, inventory policies, CSV/XLSX profiling and cleaned CSV export, supplier scorecards, ABC/XYZ segmentation, bounded PDF field extraction, executive operations reporting, consent-gated SMS/WhatsApp queueing, multilingual translation and speech generation, provider configuration visibility, and audit history. See [the integration and data workspace guide](docs/INTEGRATIONS_AND_DATA_WORKSPACE.md) for API paths, provider setup and remaining release gates.


- [Integration and data workspace guide](docs/INTEGRATIONS_AND_DATA_WORKSPACE.md)
- [End-to-end feature test plan](docs/FEATURE_TEST_PLAN.md)
