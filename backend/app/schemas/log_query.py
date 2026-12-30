from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class LogEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    service_name: str
    environment: str
    severity: str
    message: str
    occurred_at: datetime
    received_at: datetime
    source: str | None
    trace_id: str | None
    span_id: str | None
    attributes: dict[str, Any]


class LogListResponse(BaseModel):
    items: list[LogEntryRead]
    total: int
    limit: int
    offset: int
