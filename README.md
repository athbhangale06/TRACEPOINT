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
| Object archive | Amazon S3 (private, optional) |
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
- Archive a bounded log time range to private S3: `POST http://localhost:8000/api/v1/archives/logs?start_time=...&end_time=...`
- Log explorer API: `GET http://localhost:8000/api/v1/logs` (search, filters, pagination)
- Detection API: `GET http://localhost:8000/api/v1/detections` (recurring errors and error-volume spikes)
- Incident synchronization: `POST http://localhost:8000/api/v1/incidents/sync` (materializes current detections)
- Incident list: `GET http://localhost:8000/api/v1/incidents` (status, severity, service, and environment filters)
- Incident detail and evidence timeline: `GET http://localhost:8000/api/v1/incidents/{incident_id}`
- Incident lifecycle: `PATCH http://localhost:8000/api/v1/incidents/{incident_id}/status`
- Generate root-cause analysis: `POST http://localhost:8000/api/v1/incidents/{incident_id}/analysis`
- Latest analysis: `GET http://localhost:8000/api/v1/incidents/{incident_id}/analysis/latest`
- Analysis history: `GET http://localhost:8000/api/v1/incidents/{incident_id}/analysis`
- Operational dashboard: `http://localhost:3000/`
- Log Explorer interface: `http://localhost:3000/logs`
- Operational dashboard API: `GET http://localhost:8000/api/v1/dashboard/overview?window_hours=24` (live log, service, trend, and incident aggregates)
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

The ingestion endpoint accepts 1–500 records per request and returns HTTP 202 with accepted record IDs. `occurred_at` must include a timezone. Unknown request fields are rejected to catch instrumentation mistakes early. When `TRACEPOINT_INGEST_API_KEY` is configured, send it in the `X-Tracepoint-API-Key` request header. Local development can leave the key unset; production refuses to start without it.

### Detection engine

The first detection rules are deterministic and evidence-backed:

- **Recurring errors:** groups ERROR and CRITICAL events by service and a normalized message fingerprint. Variable UUIDs, hexadecimal values, and numeric values are normalized so repeated instances of the same underlying error can be grouped.
- **Error-volume spikes:** compares the current time window with the immediately preceding window of equal length for each service and environment. A spike is reported only after the configurable minimum event count and increase ratio are reached.

Call `GET /api/v1/detections` to evaluate recent logs. Supported query parameters are `window_minutes` (default 15), `recurrence_threshold` (default 3), `spike_ratio` (default 3), and `spike_minimum` (default 5). Each detection includes its rule, counts, time range, sample message, and up to ten evidence log IDs. These are rule-based signals, not claims of confirmed root cause.

### Incident management

Incidents are created only when an operator or integration calls `POST /api/v1/incidents/sync`. This evaluates current detection results and creates or refreshes incidents idempotently; an empty database remains empty. Each incident retains links to the log records that support it. Operators can list and filter incidents, inspect the chronological evidence timeline, and move incidents through `OPEN`, `ACKNOWLEDGED`, and `RESOLVED` states. Refreshing an incident never silently reopens a resolved incident.

### Operational dashboard

The dashboard reads persisted telemetry and incidents from the backend. `GET /api/v1/dashboard/overview` supports `window_hours` from 1 to 168 and returns log totals, ERROR/CRITICAL counts and rate, severity distribution, service/environment activity, time-bucket trends, recent log records, and recent incidents. The frontend provides 24-hour and 7-day views. A service appears only after it has reported logs in the selected period; no service health is inferred from missing data. An empty time window displays an explicit no-telemetry state rather than fabricated metrics or charts. Dashboard aggregates do not create or modify records.

### Production container deployment

Production container definitions are provided in `backend/Dockerfile`, `frontend/Dockerfile`, and `compose.deploy.yaml`. The backend image excludes test dependencies and runs as a non-root user. The frontend uses Next.js standalone output and a non-root runtime. The deployment compose file waits for PostgreSQL, applies Alembic migrations as a one-shot service, then starts the API and frontend. PostgreSQL data is stored in a named persistent volume.

1. Copy `deploy.env.example` to a private file such as `.env.production` and replace every placeholder with strong, environment-specific values.
2. Set `TRACEPOINT_CORS_ORIGINS` to the exact HTTPS frontend origin and `NEXT_PUBLIC_API_URL` to the public HTTPS API origin.
3. Generate a high-entropy `TRACEPOINT_INGEST_API_KEY`. Trusted application log shippers must send it in the `X-Tracepoint-API-Key` header. Never put this key in a browser bundle or frontend environment variable.
4. Build and start the stack with `docker compose --env-file .env.production -f compose.deploy.yaml up --build -d`.
5. Put the frontend and API behind a TLS-terminating reverse proxy or managed HTTPS ingress. Do not expose the database publicly. Configure persistent volume backups and test restoration before accepting important telemetry.

The production API refuses to start if the ingestion key or explicit CORS origins are missing. Swagger, ReDoc, and the raw OpenAPI schema endpoints are disabled in production. The API exposes process health at `/api/v1/health` and database readiness at `/api/v1/health/ready`.

**Access-control limitation:** the ingestion endpoint has API-key protection, but interactive dashboard, log-reading, incident-management, and analysis endpoints do not yet have user identity or role-based access control. Do not expose those endpoints to an untrusted public network. Place the application behind an identity-aware access gateway or restrict it to a trusted private network until user authentication and authorization are implemented. The ingestion key is not a substitute for user login.

The compose file is a deployment starting point, not a managed cloud deployment. It does not provision a domain, TLS certificate, hosted database, automated backups, or cloud monitoring. No cloud resources are created by CI.

### Amazon S3 log archives

TRACEPOINT can explicitly archive persisted log records to a private Amazon S3 bucket. Configure `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION=ap-south-1`, and `TRACEPOINT_S3_BUCKET` in the backend environment. The AWS SDK reads the credentials from environment variables; never place them in frontend variables, source control, or chat. The S3 bucket should keep Block Public Access enabled and use server-side encryption.

Call `POST /api/v1/archives/logs` with timezone-aware `start_time` and `end_time` query parameters and the `X-Tracepoint-API-Key` header when an ingestion key is configured. Each request archives at most 10,000 matching persisted log records over a maximum 31-day range as newline-delimited JSON. The operation is explicit: TRACEPOINT does not upload logs automatically, does not create sample objects, and does not delete database records. Empty ranges create no S3 object. The IAM policy should be limited to `s3:ListBucket`, `s3:GetObject`, and `s3:PutObject` on the dedicated archive bucket.

S3 archival is optional. If no bucket is configured, the endpoint returns HTTP 503 and the rest of TRACEPOINT continues to work. S3 request and storage charges may apply when objects are uploaded; monitor AWS billing and configure lifecycle retention deliberately before archiving large volumes.

### AI root-cause analysis

TRACEPOINT generates incident analysis only when an operator requests it. Each run is persisted so engineers can review the latest result and previous analysis history.

- **Observed facts** are separated from **possible causes**.
- Every fact and hypothesis returned by an AI provider must reference log IDs supplied to that analysis. References not present in the incident evidence are discarded.
- Hypotheses include a confidence indicator and must not be presented as confirmed root causes.
- Recommended investigation steps include priority and supporting evidence references.
- The analysis records its provider, model, generation time, and limitations.

**Privacy and fallback behaviour:** External AI is disabled by default. Without explicit server-side configuration, TRACEPOINT uses local deterministic log-pattern heuristics and does not send logs to an external provider. To opt in to OpenAI, configure `TRACEPOINT_AI_ENABLED=true` and `TRACEPOINT_AI_API_KEY` in the backend environment. The key must never be placed in frontend variables or committed to source control. When external AI is enabled, only up to 25 linked log messages are sent; common credential patterns and email addresses are redacted, and the Responses API request sets `store=false`. Provider errors, invalid output, or missing evidence references trigger the local fallback rather than blocking incident investigation. Review your organization's data-handling requirements before enabling external processing.

The local analysis is intentionally conservative. It can identify common signatures such as timeouts, refused connections, connection-pool exhaustion, memory errors, permission failures, DNS failures, and rate limiting. It does not claim to prove causality, and it explicitly reports missing telemetry such as metrics, traces, deployment history, and infrastructure events.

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

1. Project foundation and CI — complete.
2. PostgreSQL persistence and structured log ingestion — complete.
3. Log exploration — complete.
4. Deterministic detection engine — complete.
5. Incident management — complete.
6. Evidence-backed root-cause analysis — complete.
7. Operational dashboard — complete.
8. Security hardening, container builds, deployment configuration, and expanded CI — implemented; hosted production rollout and full user authentication remain outstanding.

## Data and security

TRACEPOINT does not ship with pre-filled, seeded, demo, or sample records. A newly deployed instance must start with an empty log store, and the interface must show an honest empty state until a connected application sends real logs. Do not automatically insert example records during application startup, database migrations, or deployment.

Synthetic log records are permitted only as isolated automated-test fixtures and must never be inserted into a developer's shared database, staging environment, or production database. Do not commit real customer logs, credentials, API keys, or secrets. Configure environment-specific origins and credentials outside source control.
