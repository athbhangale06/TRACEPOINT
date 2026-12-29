from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.log_entry import LogEntry
from app.schemas.log import LogBatchCreate, LogIngestionResult

router = APIRouter(prefix="/logs", tags=["Logs"])


@router.post(
    "/batch",
    response_model=LogIngestionResult,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ingest a batch of structured application logs",
)
def ingest_log_batch(payload: LogBatchCreate, db: Session = Depends(get_db)) -> LogIngestionResult:
    """Validate and persist up to 500 log events in one transaction."""
    entries = [LogEntry(**item.model_dump()) for item in payload.logs]
    db.add_all(entries)
    db.commit()
    for entry in entries:
        db.refresh(entry)
    return LogIngestionResult(accepted=len(entries), log_ids=[entry.id for entry in entries])
