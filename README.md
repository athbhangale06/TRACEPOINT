# TRACEPOINT

**Application monitoring, incident detection, and evidence-backed root-cause analysis.**

TRACEPOINT is an engineering platform that turns structured application telemetry into actionable incident context. It is designed around reliable ingestion, explainable detection, correlated incident timelines, and analysis that distinguishes observed facts from hypotheses.

## Platform capabilities

- Accept structured application logs through a REST API.
- Store, browse, search, and filter application logs.
- Detect recurring errors and unusual patterns.
- Group related events into incidents with severity and status.
- Present incident timelines and supporting evidence.
- Generate root-cause hypotheses and remediation suggestions while clearly separating observed facts from hypotheses.
- Provide an operational dashboard for application health, incidents, and trends.

## Technology

| Layer | Technology |
| --- | --- |
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Initial detection | Deterministic rules |
| Development | GitHub Codespaces |
| CI | GitHub Actions |

## Architecture

The system is separated into a Next.js frontend and a FastAPI backend. The backend owns validation, persistence, detection, correlation, and analysis services. PostgreSQL is the primary persistence layer.

Detection begins with explainable rules. Statistical and machine-learning methods can be introduced where they provide measurable value. AI-generated analysis must cite the log evidence it relies on and label uncertain explanations as hypotheses.

## Repository structure

```text
TRACEPOINT/
├── backend/
│   ├── alembic.ini
│   ├── alembic/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   └── schemas/
│   └── tests/
├── frontend/
│   └── src/
│       ├── app/
│       └── components/
├── docker-compose.yml
└── .github/workflows/
```

## Local development

### Start PostgreSQL

From the repository root:

```bash
docker compose up -d postgres
```

The development database is available at `localhost:5432`. The compose file uses local-only development credentials; replace them before exposing any environment to a network.

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Apply the database schema:

```bash
alembic upgrade head
```

Backend endpoints:

- API root: `http://localhost:8000/`
- Process health: `http://localhost:8000/api/v1/health`
- Database readiness: `http://localhost:8000/api/v1/health/ready`
- Batch log ingestion: `POST http://localhost:8000/api/v1/logs/batch`
- Log explorer API: `GET http://localhost:8000/api/v1/logs` (search, filters, pagination)
- Detection API: `GET http://localhost:8000/api/v1/detections` (recurring errors and error-volume spikes)
- Incident synchronization: `POST http://localhost:8000/api/v1/incidents/sync` (materializes current detections)
- Incident list: `GET http://localhost:8000/api/v1/incidents` (status, severity, service, and environment filters)
- Incident detail and evidence timeline: `GET http://localhost:8000/api/v1/incidents/{incident_id}`
- Incident lifecycle: `PATCH http://localhost:8000/api/v1/incidents/{incident_id}/status`
- Log Explorer interface: `http://localhost:3000/logs`
- OpenAPI documentation: `http://localhost:8000/docs`

Example ingestion request:

```json
{
  "logs": [
    {
      "service_name": "checkout-api",
      "environment": "production",
      "severity": "ERROR",
      "message": "Payment provider request timed out",
      "occurred_at": "2026-12-29T10:30:00Z",
      "trace_id": "trace-7f2a",
      "attributes": {"provider": "example-pay", "retry": 2}
    }
  ]
}
```

The ingestion endpoint accepts 1–500 records per request and returns HTTP 202 with accepted record IDs. `occurred_at` must include a timezone. Unknown request fields are rejected to catch instrumentation mistakes early.

### Detection engine

The first detection rules are deterministic and evidence-backed:

- **Recurring errors:** groups ERROR and CRITICAL events by service and a normalized message fingerprint. Variable UUIDs, hexadecimal values, and numeric values are normalized so repeated instances of the same underlying error can be grouped.
- **Error-volume spikes:** compares the current time window with the immediately preceding window of equal length for each service and environment. A spike is reported only after the configurable minimum event count and increase ratio are reached.

Call `GET /api/v1/detections` to evaluate recent logs. Supported query parameters are `window_minutes` (default 15), `recurrence_threshold` (default 3), `spike_ratio` (default 3), and `spike_minimum` (default 5). Each detection includes its rule, counts, time range, sample message, and up to ten evidence log IDs. These are rule-based signals, not claims of confirmed root cause.

### Incident management

Incidents are created only when an operator or integration calls `POST /api/v1/incidents/sync`. This evaluates current detection results and creates or refreshes incidents idempotently; an empty database remains empty. Each incident retains links to the log records that support it. Operators can list and filter incidents, inspect the chronological evidence timeline, and move incidents through `OPEN`, `ACKNOWLEDGED`, and `RESOLVED` states. Refreshing an incident never silently reopens a resolved incident.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

The frontend runs at `http://localhost:3000`. The Log Explorer is available at `/logs`. Set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` when the backend is hosted at a different address.

### Verification

Backend tests:

```bash
cd backend
pytest -q
```

Frontend checks:

```bash
cd frontend
npm run lint
npm run typecheck
npm run build
```

GitHub Actions starts a temporary PostgreSQL 16 service, applies the Alembic migration, verifies the migration state, and runs the backend and frontend checks.

## Engineering roadmap

1. Complete the repository foundation, application configuration, service health checks, dashboard shell, and automated quality checks.
2. Add PostgreSQL models, schema migrations, and structured log ingestion.
3. Build log exploration, search, and filtering.
4. Implement recurring-error and anomaly detection.
5. Add incident grouping, status, and timelines.
6. Add evidence-backed AI root-cause analysis.
7. Build the operational dashboard.
8. Expand automated tests, observability, security, and deployment.

## Data and security

TRACEPOINT does not ship with pre-filled, seeded, demo, or sample records. A newly deployed instance must start with an empty log store, and the interface must show an honest empty state until a connected application sends real logs. Do not automatically insert example records during application startup, database migrations, or deployment.

Synthetic log records are permitted only as isolated automated-test fixtures and must never be inserted into a developer's shared database, staging environment, or production database. Do not commit real customer logs, credentials, API keys, or secrets. Configure environment-specific origins and credentials outside source control.
