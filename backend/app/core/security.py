import hmac

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def require_ingestion_key(
    provided_key: str | None = Header(default=None, alias="X-Tracepoint-API-Key"),
) -> None:
    """Require the configured server-side key for application log ingestion."""
    settings = get_settings()
    expected_key = settings.ingest_api_key.strip()
    if not expected_key:
        if settings.environment.lower() in {"production", "prod"}:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Log ingestion is not configured",
            )
        return

    if not provided_key or not hmac.compare_digest(provided_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid ingestion API key is required",
        )
