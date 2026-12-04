# SupplyMind AI — local pilot, v0.1.0

A database-backed first implementation of the PS-02 SupplyMind AI specification. This release is **not the completed 18-milestone enterprise application**, has no live LLM, and is not approved for public production deployment. It uses fictional demonstration organizations only. No real external purchases, deliveries, or financial commitments are issued.

## Start locally (Windows PowerShell)

```powershell
cd supplymind-ai
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/. Linux/macOS: replace `py` with `python3` and the virtualenv executable with `.venv/bin/python`. Do not bind the local pilot to public interfaces. The first startup initializes a local SQLite database; records persist across restarts. For explicit schema installation use `alembic upgrade head` on an empty database before first startup. Keep your database private. Dependencies were tested with the versions installed in the development runtime (Python 3.13); new installation from package registries was blocked by DNS in that runtime.

## Demonstration workflow

1. Register a local administrator account with a unique fictional email and a password of at least 12 characters. No Auth0 or Google credentials are required. Emails are not verified in this pilot. Never reuse a real account password.
2. Create a demo organization. Keep its initial budget at ₹30,00,000 for the provided laptop example.
3. On Control tower, load the laptop disruption example. This creates 1 product, 1 warehouse, 3 suppliers and offers, 1 order and a disruption; it is intentionally much smaller than the requested full dataset.
4. Open Team invitations, create a finance reviewer invitation using a different fictional email. Copy the token privately. In a separate browser profile, register the matching email and accept the invitation via the workspace form.
5. As administrator, open Recovery & approvals and calculate the recovery proposal. Stock = 120 units; demand = 200 units; shortage = 80. Supplier B has a qualifying 2-day lead time and 100-unit capacity, so the procurement cost is ₹26,80,000 under the model's assumptions. Supplier B is not hardcoded; costs, lead times, quantities and capacity are editable.
6. As finance reviewer, approve the proposal. Switch back to administrator, refresh the recovery view, and execute. The app stores reservations, purchase records, a planned shipment, budget commitments, status changes and audit evidence in a single database transaction. Verify persisted records. Execution replay does not duplicate purchases.
7. Use the tool console to execute eleven read-only business tools against the order. Results and trace IDs are recorded in the audit log. These tools have explicit selection, not autonomous AI routing.
8. Use What-if analysis before or after planning to compare changes in demand, deadlines or budget. The scenario calculation does not modify inventory or orders. It is not a discrete-event digital twin.

## Tests

Install `pytest==9.0.2` and `httpx==0.28.1` in the local virtualenv and run:

```bash
python -m pytest -q
node --check app/static/app.js
```

The tests use a fresh, isolated SQLite file; no external service is contacted. Eleven tests passed in the authoring environment. `tests/browser_smoke.py` is a separate optional Playwright/Chromium test. The attempt in the authoring environment was blocked by browser administrator policy at navigation, not passed. PostgreSQL and cloud deployment tests were not run.

## Authentication design and limitations

Auth0 was intentionally removed. Passwords are Argon2-hashed, random session tokens are hashed in storage, cookies are HttpOnly/SameSite=Strict, sessions expire, request protection headers are enforced, staff tokens expire and are single-use, and the backend checks organization membership and permissions. There is no hardcoded login. Email verification, password reset, distributed rate limiting, account recovery, Google OAuth, complete permission matrix, and hardened HTTPS deployment remain unimplemented. **Production startup is intentionally disabled** until these and PostgreSQL security/integration gates are completed. This is not a security certification.

## Optimization scope

Exact integer single-SKU linear unit-cost allocation, subject to unreserved inventory, eligible supplier capacity, the stated lead-time deadline and remaining budget. Under the documented simplified assumptions, sorting by unit cost is exact. No independent transportation legs, multi-product objective, fixed charges, minimum order quantities, or warehouse capacity constraints are modeled. Purchase records are internal demo records, not transmitted purchase orders. Planned shipments are not fulfilled deliveries. `OPTIMAL` refers only to this limited mathematical model. OR-Tools and SimPy were not available locally.

## Layout and infrastructure

- `app/main.py`: FastAPI API, authentication, tenant checks, transactional business workflow.
- `app/db.py`: SQLAlchemy data models and connection configuration.
- `app/optimizer.py`: deterministic allocation solver.
- `app/tools.py`: read-only typed-input tool registry and handlers.
- `app/static/`: responsive same-origin browser interface.
- `migrations/`: explicit Alembic initial migration.
- `tests/`: API tests and optional browser smoke script.
- `docs/original-requirements.md`: original specification (including superseded Auth0 references).
- `docs/PROGRESS.md`: milestone tracker and remaining blockers.
- `.github/workflows/ci.yml`, `Dockerfile`: starter configurations; cloud/container build not verified.

The original Next.js, Neon PostgreSQL, LangGraph, Gemini, Redis, Langfuse, FastMCP, OR-Tools, SimPy and 23-locale stack remains the target. This offline implementation uses a same-origin HTML/CSS/JavaScript UI and SQLite for local tests rather than pretending unavailable dependencies have been integrated. PostgreSQL connection support is configured through SQLAlchemy but not verified, and tenant isolation is application enforced, not database RLS. No external keys are included.

## Current architecture and integration references

- [Architecture and operating guide](docs/ARCHITECTURE.md)
- [Mandatory tool audit](docs/TOOL_AUDIT.md)
- [Native MCP integration](docs/MCP.md)

The application remains an internally governed, security-review-pending workspace. No external financial execution is enabled. A green build does not certify full production readiness.
