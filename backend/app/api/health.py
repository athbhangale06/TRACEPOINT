from fastapi import APIRouter

router = APIRouter()


@router.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Return a lightweight status response for uptime checks."""
    return {"status": "ok", "service": "tracepoint-api"}
