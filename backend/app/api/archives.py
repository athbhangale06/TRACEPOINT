from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.security import require_ingestion_key
from app.db.session import get_db
from app.services.s3_archive import S3ArchiveNotConfiguredError, archive_logs_to_s3

router = APIRouter(prefix="/archives", tags=["Archives"])


class LogArchiveResponse(BaseModel):
    archived_count: int
    bucket: str
    object_key: str | None


@router.post(
    "/logs",
    response_model=LogArchiveResponse,
    summary="Archive a time range of stored logs to private Amazon S3 storage",
)
def archive_log_range(
    start_time: datetime,
    end_time: datetime,
    db: Session = Depends(get_db),
    _: None = Depends(require_ingestion_key),
) -> LogArchiveResponse:
    """Archive up to 10,000 persisted log records in a bounded time range."""
    if start_time.tzinfo is None or start_time.utcoffset() is None:
        raise HTTPException(status_code=422, detail="start_time must include a timezone")
    if end_time.tzinfo is None or end_time.utcoffset() is None:
        raise HTTPException(status_code=422, detail="end_time must include a timezone")
    if start_time > end_time:
        raise HTTPException(status_code=422, detail="start_time must be earlier than or equal to end_time")
    if end_time - start_time > timedelta(days=31):
        raise HTTPException(status_code=422, detail="Archive ranges cannot exceed 31 days")

    try:
        result = archive_logs_to_s3(db, start_time, end_time)
    except S3ArchiveNotConfiguredError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Amazon S3 archival is not configured",
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    except Exception:
        # Do not return SDK details, credentials, bucket policy, or account information.
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Amazon S3 archive upload failed; check backend configuration and IAM permissions",
        )
    return LogArchiveResponse(**result)
