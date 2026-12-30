from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.incident import Incident, IncidentEvidence
from app.models.log_entry import LogEntry
from app.schemas.detection import DetectionItem
from app.services.detection import detect_patterns


def sync_detected_incidents(
    db: Session,
    *,
    window_minutes: int = 15,
    recurrence_threshold: int = 3,
    spike_ratio: float = 3.0,
    spike_minimum: int = 5,
) -> tuple[int, int, int, int, list[Incident]]:
    """Materialize current detections as idempotent incidents and link log evidence."""
    now = datetime.now(timezone.utc)
    from datetime import timedelta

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
    detections = detect_patterns(
        logs,
        window_minutes=window_minutes,
        recurrence_threshold=recurrence_threshold,
        spike_ratio=spike_ratio,
        spike_minimum=spike_minimum,
        now=now,
    )

    created = updated = linked = 0
    touched: list[Incident] = []
    for detection in detections.detections:
        correlation_key = _correlation_key(detection)
        incident = db.scalar(
            select(Incident).where(Incident.correlation_key == correlation_key)
        )
        if incident is None:
            incident = Incident(
                correlation_key=correlation_key,
                detection_type=detection.detection_type,
                title=detection.title,
                summary=detection.summary,
                service_name=detection.service_name,
                environment=detection.environment,
                severity=detection.severity,
                status="OPEN",
                occurrences=detection.occurrences,
                first_seen=detection.first_seen,
                last_seen=detection.last_seen,
                metadata_json={
                    "fingerprint": detection.fingerprint,
                    "rule": detection.rule,
                    "baseline_occurrences": detection.baseline_occurrences,
                    "observed_ratio": detection.observed_ratio,
                },
            )
            db.add(incident)
            db.flush()
            created += 1
        else:
            # Preserve operator-owned status. Refresh evidence and facts without
            # silently reopening an incident that an operator has resolved.
            incident.title = detection.title
            incident.summary = detection.summary
            incident.severity = detection.severity
            incident.occurrences = max(incident.occurrences, detection.occurrences)
            incident.first_seen = min(_as_utc(incident.first_seen), _as_utc(detection.first_seen))
            incident.last_seen = max(_as_utc(incident.last_seen), _as_utc(detection.last_seen))
            incident.metadata_json = {
                "fingerprint": detection.fingerprint,
                "rule": detection.rule,
                "baseline_occurrences": detection.baseline_occurrences,
                "observed_ratio": detection.observed_ratio,
            }
            updated += 1

        existing_ids = set(
            db.scalars(
                select(IncidentEvidence.log_id).where(
                    IncidentEvidence.incident_id == incident.id
                )
            ).all()
        )
        new_ids = [log_id for log_id in detection.evidence_log_ids if log_id not in existing_ids]
        for log_id in new_ids:
            db.add(IncidentEvidence(incident_id=incident.id, log_id=log_id))
        linked += len(new_ids)
        touched.append(incident)

    db.commit()
    for incident in touched:
        db.refresh(incident)
    return len(detections.detections), created, updated, linked, touched


def get_incident_evidence(db: Session, incident_id: UUID) -> list[tuple[IncidentEvidence, LogEntry]]:
    rows = db.execute(
        select(IncidentEvidence, LogEntry)
        .join(LogEntry, IncidentEvidence.log_id == LogEntry.id)
        .where(IncidentEvidence.incident_id == incident_id)
        .order_by(LogEntry.occurred_at.asc(), LogEntry.received_at.asc())
    ).all()
    return list(rows)


def _correlation_key(detection: DetectionItem) -> str:
    if detection.detection_type == "RECURRING_ERROR" and detection.fingerprint:
        return f"recurring:{detection.service_name}:{detection.environment}:{detection.fingerprint}"
    return f"spike:{detection.service_name}:{detection.environment}"


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def transition_incident(incident: Incident, new_status: str) -> None:
    """Apply a valid operator-requested incident lifecycle transition."""
    allowed = {
        "OPEN": {"ACKNOWLEDGED", "RESOLVED"},
        "ACKNOWLEDGED": {"OPEN", "RESOLVED"},
        "RESOLVED": {"OPEN"},
    }
    if new_status == incident.status:
        return
    if new_status not in allowed[incident.status]:
        raise ValueError(f"Cannot transition incident from {incident.status} to {new_status}.")
    now = datetime.now(timezone.utc)
    incident.status = new_status
    incident.updated_at = now
    if new_status == "ACKNOWLEDGED":
        incident.acknowledged_at = now
        incident.resolved_at = None
    elif new_status == "RESOLVED":
        incident.resolved_at = now
    else:
        incident.resolved_at = None
