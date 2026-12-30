from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.archives import router as archives_router
from app.api.dashboard import router as dashboard_router
from app.api.detections import router as detections_router
from app.api.health import router as health_router
from app.api.incidents import router as incidents_router
from app.api.logs import router as logs_router
from app.api.root_cause import router as root_cause_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="TRACEPOINT API",
    description=(
        "Application monitoring, incident detection, and "
        "evidence-backed root-cause analysis."
    ),
    version="0.8.0",
    docs_url="/docs" if settings.environment.lower() not in {"production", "prod"} else None,
    redoc_url="/redoc" if settings.environment.lower() not in {"production", "prod"} else None,
    openapi_url="/openapi.json" if settings.environment.lower() not in {"production", "prod"} else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Tracepoint-API-Key"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    return {
        "service": "TRACEPOINT API",
        "status": "running",
        "documentation": "/docs" if settings.environment.lower() not in {"production", "prod"} else "disabled",
        "health": "/api/v1/health",
    }


app.include_router(health_router, prefix="/api/v1")
app.include_router(archives_router, prefix="/api/v1")
app.include_router(logs_router, prefix="/api/v1")
app.include_router(detections_router, prefix="/api/v1")
app.include_router(incidents_router, prefix="/api/v1")
app.include_router(root_cause_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
