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
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/
│       └── components/
├── .github/workflows/
└── README.md
```

## Local development

### Backend

Run these commands from the repository root:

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
.venv\\Scripts\\Activate.ps1
```

Create or upgrade the database schema with Alembic:

```bash
alembic upgrade head
```

Backend endpoints:

- API root: `http://localhost:8000/`
- Health: `http://localhost:8000/api/v1/health`
- Batch log ingestion: `POST http://localhost:8000/api/v1/logs/batch`
- OpenAPI documentation: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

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

The endpoint accepts 1–500 records per request and returns HTTP 202 with the accepted record IDs. `occurred_at` must include a timezone. Unknown request fields are rejected to catch instrumentation mistakes early.

### Frontend

Open a second terminal from the repository root:

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

The frontend runs at `http://localhost:3000`. Set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` when the backend is hosted at a different address.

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

Use synthetic logs during development. Do not commit credentials, API keys, secrets, or real customer log data. Configure environment-specific origins and credentials outside source control.
