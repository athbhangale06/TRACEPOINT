from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.incident import Incident
from app.models.log_entry import LogEntry
from app.schemas.dashboard import (
    DashboardIncidentItem,
    DashboardLogItem,
    DashboardResponse,
    DashboardService,
    DashboardTrendPoint,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardResponse, summary="Get live operational dashboard data")
def dashboard_overview(
    window_hours: Annotated[int, Query(ge=1, le=168)] = 24,
    db: Session = Depends(get_db),
) -> DashboardResponse:
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(hours=window_hours)
    log_window = (LogEntry.occurred_at >= window_start, LogEntry.occurred_at <= now)

    total_logs = db.scalar(select(func.count()).select_from(LogEntry).where(*log_window)) or 0
    error_logs = db.scalar(
        select(func.count()).select_from(LogEntry).where(
            *log_window, LogEntry.severity.in_([ "ERROR", "CRITICAL" ])
        )
    ) or 0

    severity_rows = db.execute(
        select(LogEntry.severity, func.count())
        .where(*log_window)
        .group_by(LogEntry.severity)
    ).all()
    severity_counts = {severity: count for severity, count in severity_rows}

    service_rows = db.execute(
        select(
            LogEntry.service_name,
            LogEntry.environment,
            func.count(),
            func.sum(case((LogEntry.severity.in_(["ERROR", "CRITICAL"]), 1), else_=0)),
            func.max(LogEntry.occurred_at),
        )
        .where(*log_window)
        .group_by(LogEntry.service_name, LogEntry.environment)
        .order_by(func.max(LogEntry.occurred_at).desc())
    ).all()
    services = [
        DashboardService(
            service_name=name,
            environment=environment,
            total_logs=count,
            error_logs=int(errors or 0),
            last_seen=last_seen,
        )
        for name, environment, count, errors, last_seen in service_rows
    ]

    incident_rows = db.execute(
        select(Incident.status, func.count())
        .where(Incident.created_at >= window_start, Incident.created_at <= now)
        .group_by(Incident.status)
    ).all()
    incident_counts = {"OPEN": 0, "ACKNOWLEDGED": 0, "RESOLVED": 0}
    incident_counts.update({status: count for status, count in incident_rows})

    bucket_count = min(window_hours, 24)
    bucket_width = timedelta(hours=window_hours / bucket_count)
    trend = []
    for index in range(bucket_count):
        bucket_start = window_start + bucket_width * index
        bucket_end = window_start + bucket_width * (index + 1)
        bucket_filter = (
            LogEntry.occurred_at >= bucket_start,
            LogEntry.occurred_at < bucket_end if index < bucket_count - 1 else LogEntry.occurred_at <= now,
        )
        bucket_total = db.scalar(
            select(func.count()).select_from(LogEntry).where(*bucket_filter)
        ) or 0
        bucket_errors = db.scalar(
            select(func.count()).select_from(LogEntry).where(
                *bucket_filter, LogEntry.severity.in_(["ERROR", "CRITICAL"])
            )
        ) or 0
        trend.append(
            DashboardTrendPoint(
                bucket_start=bucket_start,
                total_logs=bucket_total,
                error_logs=bucket_errors,
            )
        )

    recent_log_rows = db.scalars(
        select(LogEntry)
        .where(*log_window)
        .order_by(LogEntry.occurred_at.desc())
        .limit(8)
    ).all()
    recent_logs = [
        DashboardLogItem(
            id=str(item.id),
            service_name=item.service_name,
            environment=item.environment,
            severity=item.severity,
            message=item.message,
            occurred_at=item.occurred_at,
        )
        for item in recent_log_rows
    ]

    recent_incident_rows = db.scalars(
        select(Incident)
        .where(Incident.created_at >= window_start, Incident.created_at <= now)
        .order_by(Incident.last_seen.desc())
        .limit(5)
    ).all()
    recent_incidents = [
        DashboardIncidentItem(
            id=str(item.id),
            title=item.title,
            service_name=item.service_name,
            environment=item.environment,
            severity=item.severity,
            status=item.status,
            occurrences=item.occurrences,
            last_seen=item.last_seen,
        )
        for item in recent_incident_rows
    ]

    return DashboardResponse(
        generated_at=now,
        window_hours=window_hours,
        window_start=window_start,
        total_logs=total_logs,
        error_logs=error_logs,
        error_rate_percent=round((error_logs / total_logs) * 100, 2) if total_logs else 0.0,
        severity_counts=severity_counts,
        incident_counts=incident_counts,
        services=services,
        trend=trend,
        recent_logs=recent_logs,
        recent_incidents=recent_incidents,
    )
