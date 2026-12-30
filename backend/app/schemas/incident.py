from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

IncidentStatus = Literal["OPEN", "ACKNOWLEDGED", "RESOLVED"]
IncidentSeverity = Literal["ERROR", "CRITICAL"]


class IncidentStatusUpdate(BaseModel):
    status: IncidentStatus


class IncidentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    summary: str
    service_name: str
    environment: str
    detection_type: str
    severity: IncidentSeverity
    status: IncidentStatus
    occurrences: int
    first_seen: datetime
    last_seen: datetime
    created_at: datetime
    updated_at: datetime
    acknowledged_at: datetime | None
    resolved_at: datetime | None


class IncidentEvidenceRead(BaseModel):
    log_id: UUID
    service_name: str
    environment: str
    severity: str
    message: str
    occurred_at: datetime
    trace_id: str | None
    source: str | None
    attributes: dict[str, Any]


class IncidentDetail(IncidentSummary):
    correlation_key: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    evidence: list[IncidentEvidenceRead]


class IncidentListResponse(BaseModel):
    items: list[IncidentSummary]
    total: int
    limit: int
    offset: int


class IncidentSyncResult(BaseModel):
    evaluated_detections: int
    created: int
    updated: int
    linked_evidence: int
    incidents: list[IncidentSummary]
