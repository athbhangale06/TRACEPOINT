from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.incident import Incident
from app.schemas.incident import (
    IncidentDetail,
    IncidentEvidenceRead,
    IncidentListResponse,
    IncidentStatusUpdate,
    IncidentSummary,
    IncidentSyncResult,
)
from app.services.incidents import get_incident_evidence, sync_detected_incidents, transition_incident

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.post(
    "/sync",
    response_model=IncidentSyncResult,
    summary="Create or refresh incidents from current detection results",
)
def sync_incidents(
    window_minutes: Annotated[int, Query(ge=1, le=1440)] = 15,
    recurrence_threshold: Annotated[int, Query(ge=2, le=100)] = 3,
    spike_ratio: Annotated[float, Query(ge=1.5, le=100)] = 3.0,
    spike_minimum: Annotated[int, Query(ge=2, le=1000)] = 5,
    db: Session = Depends(get_db),
) -> IncidentSyncResult:
    evaluated, created, updated, linked, incidents = sync_detected_incidents(
        db,
        window_minutes=window_minutes,
        recurrence_threshold=recurrence_threshold,
        spike_ratio=spike_ratio,
        spike_minimum=spike_minimum,
    )
    return IncidentSyncResult(
        evaluated_detections=evaluated,
        created=created,
        updated=updated,
        linked_evidence=linked,
        incidents=[IncidentSummary.model_validate(item) for item in incidents],
    )


@router.get("", response_model=IncidentListResponse, summary="List and filter incidents")
def list_incidents(
    incident_status: Annotated[str | None, Query(alias="status")] = None,
    severity: str | None = None,
    service_name: Annotated[str | None, Query(max_length=120)] = None,
    environment: Annotated[str | None, Query(max_length=80)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    db: Session = Depends(get_db),
) -> IncidentListResponse:
    if incident_status and incident_status.upper() not in {"OPEN", "ACKNOWLEDGED", "RESOLVED"}:
        raise HTTPException(status_code=422, detail="status must be OPEN, ACKNOWLEDGED, or RESOLVED")
    if severity and severity.upper() not in {"ERROR", "CRITICAL"}:
        raise HTTPException(status_code=422, detail="severity must be ERROR or CRITICAL")

    filters = []
    if incident_status:
        filters.append(Incident.status == incident_status.upper())
    if severity:
        filters.append(Incident.severity == severity.upper())
    if service_name and service_name.strip():
        filters.append(Incident.service_name == service_name.strip())
    if environment and environment.strip():
        filters.append(Incident.environment == environment.strip())

    statement = select(Incident)
    count_statement = select(func.count()).select_from(Incident)
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = db.scalar(count_statement) or 0
    items = db.scalars(
        statement.order_by(Incident.last_seen.desc(), Incident.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return IncidentListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get("/{incident_id}", response_model=IncidentDetail, summary="Get incident details and evidence timeline")
def get_incident(incident_id: UUID, db: Session = Depends(get_db)) -> IncidentDetail:
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    rows = get_incident_evidence(db, incident_id)
    evidence = [
        IncidentEvidenceRead(
            log_id=log.id,
            service_name=log.service_name,
            environment=log.environment,
            severity=log.severity,
            message=log.message,
            occurred_at=log.occurred_at,
            trace_id=log.trace_id,
            source=log.source,
            attributes=log.attributes,
        )
        for _, log in rows
    ]
    return IncidentDetail(
        **IncidentSummary.model_validate(incident).model_dump(),
        correlation_key=incident.correlation_key,
        metadata=incident.metadata_json,
        evidence=evidence,
    )


@router.patch("/{incident_id}/status", response_model=IncidentSummary, summary="Update incident lifecycle status")
def update_incident_status(
    incident_id: UUID,
    payload: IncidentStatusUpdate,
    db: Session = Depends(get_db),
) -> IncidentSummary:
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    try:
        transition_incident(incident, payload.status)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    db.commit()
    db.refresh(incident)
    return IncidentSummary.model_validate(incident)
