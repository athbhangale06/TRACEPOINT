from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db

router = APIRouter()


@router.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Return a lightweight process-level status response for uptime checks."""
    return {"status": "ok", "service": "tracepoint-api"}


@router.get("/health/ready", tags=["Health"])
def readiness_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Confirm that the API can reach its configured database."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        ) from exc
    return {"status": "ready", "service": "tracepoint-api", "database": "connected"}
