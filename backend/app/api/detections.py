from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.log_entry import LogEntry
from app.schemas.detection import DetectionResponse
from app.services.detection import detect_patterns

router = APIRouter(prefix="/detections", tags=["Detection"])


@router.get(
    "",
    response_model=DetectionResponse,
    summary="Evaluate recent logs for recurring errors and volume spikes",
)
def get_detections(
    window_minutes: Annotated[int, Query(ge=1, le=1440)] = 15,
    recurrence_threshold: Annotated[int, Query(ge=2, le=100)] = 3,
    spike_ratio: Annotated[float, Query(ge=1.5, le=100)] = 3.0,
    spike_minimum: Annotated[int, Query(ge=2, le=1000)] = 5,
    db: Session = Depends(get_db),
) -> DetectionResponse:
    """Run explainable detection rules over the current and comparison windows."""
    now = datetime.now(timezone.utc)
    since = now - timedelta(minutes=window_minutes * 2)
    logs = db.scalars(
        select(LogEntry)
        .where(
            LogEntry.occurred_at >= since,
            LogEntry.occurred_at <= now,
            LogEntry.severity.in_({"ERROR", "CRITICAL"}),
        )
        .order_by(LogEntry.occurred_at.desc())
        .limit(10_000)
    ).all()
    return detect_patterns(
        logs,
        window_minutes=window_minutes,
        recurrence_threshold=recurrence_threshold,
        spike_ratio=spike_ratio,
        spike_minimum=spike_minimum,
        now=now,
    )
