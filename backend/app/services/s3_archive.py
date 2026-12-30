import json
from datetime import datetime, timezone
from uuid import uuid4

import boto3
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.log_entry import LogEntry


class S3ArchiveNotConfiguredError(Exception):
    """Raised when S3 archival has not been configured."""


def archive_logs_to_s3(
    db: Session,
    start_time: datetime,
    end_time: datetime,
) -> dict[str, str | int | None]:
    """Archive a bounded time range of persisted logs as newline-delimited JSON."""
    settings = get_settings()
    if not settings.s3_bucket:
        raise S3ArchiveNotConfiguredError

    entries = db.scalars(
        select(LogEntry)
        .where(LogEntry.occurred_at >= start_time, LogEntry.occurred_at <= end_time)
        .order_by(LogEntry.occurred_at.asc(), LogEntry.received_at.asc())
        .limit(10001)
    ).all()

    if len(entries) > 10000:
        raise ValueError("The selected range contains more than 10,000 logs; use a shorter range.")

    if not entries:
        return {"archived_count": 0, "bucket": settings.s3_bucket, "object_key": None}

    lines = []
    for entry in entries:
        lines.append(
            json.dumps(
                {
                    "id": str(entry.id),
                    "service_name": entry.service_name,
                    "environment": entry.environment,
                    "severity": entry.severity,
                    "message": entry.message,
                    "occurred_at": entry.occurred_at.isoformat(),
                    "received_at": entry.received_at.isoformat() if entry.received_at else None,
                    "source": entry.source,
                    "trace_id": entry.trace_id,
                    "span_id": entry.span_id,
                    "attributes": entry.attributes or {},
                },
                separators=(",", ":"),
                default=str,
            )
        )

    now = datetime.now(timezone.utc)
    object_key = f"archives/{now:%Y/%m/%d}/{uuid4()}.jsonl"
    client = boto3.client("s3", region_name=settings.aws_region)
    client.put_object(
        Bucket=settings.s3_bucket,
        Key=object_key,
        Body=("\n".join(lines) + "\n").encode("utf-8"),
        ContentType="application/x-ndjson",
        ServerSideEncryption="AES256",
    )
    return {
        "archived_count": len(entries),
        "bucket": settings.s3_bucket,
        "object_key": object_key,
    }
