from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

DetectionType = Literal["RECURRING_ERROR", "ERROR_VOLUME_SPIKE"]
DetectionSeverity = Literal["ERROR", "CRITICAL"]


class DetectionItem(BaseModel):
    detection_id: str
    detection_type: DetectionType
    title: str
    service_name: str
    environment: str
    severity: DetectionSeverity
    summary: str
    fingerprint: str | None
    occurrences: int
    baseline_occurrences: int | None
    observed_ratio: float | None
    first_seen: datetime
    last_seen: datetime
    sample_message: str
    evidence_log_ids: list[UUID]
    rule: str


class DetectionResponse(BaseModel):
    generated_at: datetime
    window_minutes: int
    total: int
    detections: list[DetectionItem]
