# TRACEPOINT

**AI-assisted application monitoring, incident detection, and root-cause analysis.**

TRACEPOINT is a portfolio project that turns structured application logs into actionable incident context. It is being developed as a modular MVP, starting with reliable log ingestion and deterministic detection before introducing statistical and AI-assisted analysis.

## MVP capabilities

- Accept structured application logs through a REST API.
- Store, browse, search, and filter application logs.
- Detect recurring errors and unusual patterns.
- Group related events into incidents with severity and status.
- Present incident timelines and supporting evidence.
- Generate root-cause hypotheses and remediation suggestions while clearly separating observed facts from hypotheses.
- Provide a dashboard for application health, incidents, and trends.

## Technology

| Layer | Technology |
| --- | --- |
| Frontend | Next.js, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL, SQLAlchemy |
| Initial detection | Deterministic rules |
| Development | GitHub Codespaces |

## Architecture direction

The initial system is split into a Next.js frontend and a FastAPI backend. The backend validates and stores incoming logs, runs detection services, and exposes APIs for log exploration and incident management. PostgreSQL is the primary persistence layer.

Detection will begin with explainable rules. Later iterations may add statistical and machine-learning methods. AI-generated analysis must cite the log evidence it relies on and label uncertain explanations as hypotheses.

## Development roadmap

1. Establish the frontend/backend project foundation and health endpoint.
2. Add PostgreSQL models and structured log ingestion.
3. Build log exploration, search, and filtering.
4. Implement recurring-error and anomaly detection.
5. Add incident grouping, status, and timelines.
6. Add evidence-backed AI root-cause analysis.
7. Build the operational dashboard.
8. Add tests and deployment configuration.

## Local development

The project is under active development. Setup instructions will be added as the application foundation is implemented.

## Safety and data

Use synthetic logs during development. Do not commit credentials, API keys, secrets, or real customer log data.

## Status

Early MVP — foundation and core modules are being implemented incrementally.
