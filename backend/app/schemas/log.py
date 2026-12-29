from datetime import datetime, timezone
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

Severity = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class LogEntryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service_name: str = Field(min_length=1, max_length=120)
    environment: str = Field(default="production", min_length=1, max_length=80)
    severity: Severity
    message: str = Field(min_length=1, max_length=20_000)
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str | None = Field(default=None, max_length=255)
    trace_id: str | None = Field(default=None, max_length=128)
    span_id: str | None = Field(default=None, max_length=128)
    attributes: dict[str, Any] = Field(default_factory=dict)

    @field_validator("occurred_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("occurred_at must include a timezone")
        return value


class LogBatchCreate(BaseModel):
    logs: list[LogEntryCreate] = Field(min_length=1, max_length=500)


class LogIngestionResult(BaseModel):
    accepted: int
    log_ids: list[UUID]
    status: Literal["accepted"] = "accepted"
