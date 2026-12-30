from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.security import require_ingestion_key
from app.db.session import get_db
from app.models.log_entry import LogEntry
from app.schemas.log import LogBatchCreate, LogIngestionResult
from app.schemas.log_query import LogListResponse

router = APIRouter(prefix="/logs", tags=["Logs"])


@router.post(
    "/batch",
    response_model=LogIngestionResult,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ingest a batch of structured application logs",
)
def ingest_log_batch(
    payload: LogBatchCreate,
    db: Session = Depends(get_db),
    _: None = Depends(require_ingestion_key),
) -> LogIngestionResult:
    """Validate and persist up to 500 log events in one transaction."""
    entries = [LogEntry(**item.model_dump()) for item in payload.logs]
    try:
        db.add_all(entries)
        db.commit()
    except Exception:
        db.rollback()
        raise
    for entry in entries:
        db.refresh(entry)
    return LogIngestionResult(accepted=len(entries), log_ids=[entry.id for entry in entries])


@router.get(
    "",
    response_model=LogListResponse,
    summary="Search and filter stored application logs",
)
def list_logs(
    q: Annotated[str | None, Query(max_length=300)] = None,
    service_name: Annotated[str | None, Query(max_length=120)] = None,
    environment: Annotated[str | None, Query(max_length=80)] = None,
    severity: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    db: Session = Depends(get_db),
) -> LogListResponse:
    """Return a newest-first, paginated view of logs with optional filters."""
    if start_time and end_time and start_time > end_time:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="start_time must be earlier than or equal to end_time",
        )
    if severity and severity.upper() not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="severity must be DEBUG, INFO, WARNING, ERROR, or CRITICAL",
        )

    filters = []
    if q and q.strip():
        term = f"%{q.strip()}%"
        filters.append(
            or_(
                LogEntry.message.ilike(term),
                LogEntry.service_name.ilike(term),
                LogEntry.trace_id.ilike(term),
                LogEntry.source.ilike(term),
            )
        )
    if service_name and service_name.strip():
        filters.append(LogEntry.service_name == service_name.strip())
    if environment and environment.strip():
        filters.append(LogEntry.environment == environment.strip())
    if severity:
        filters.append(LogEntry.severity == severity.upper())
    if start_time:
        filters.append(LogEntry.occurred_at >= start_time)
    if end_time:
        filters.append(LogEntry.occurred_at <= end_time)

    statement = select(LogEntry)
    count_statement = select(func.count()).select_from(LogEntry)
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)

    total = db.scalar(count_statement) or 0
    entries = db.scalars(
        statement.order_by(LogEntry.occurred_at.desc(), LogEntry.received_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return LogListResponse(items=entries, total=total, limit=limit, offset=offset)
