from datetime import datetime
from typing import Any

from pydantic import BaseModel


class DashboardService(BaseModel):
    service_name: str
    environment: str
    total_logs: int
    error_logs: int
    last_seen: datetime


class DashboardTrendPoint(BaseModel):
    bucket_start: datetime
    total_logs: int
    error_logs: int


class DashboardLogItem(BaseModel):
    id: str
    service_name: str
    environment: str
    severity: str
    message: str
    occurred_at: datetime


class DashboardIncidentItem(BaseModel):
    id: str
    title: str
    service_name: str
    environment: str
    severity: str
    status: str
    occurrences: int
    last_seen: datetime


class DashboardResponse(BaseModel):
    generated_at: datetime
    window_hours: int
    window_start: datetime
    total_logs: int
    error_logs: int
    error_rate_percent: float
    severity_counts: dict[str, int]
    incident_counts: dict[str, int]
    services: list[DashboardService]
    trend: list[DashboardTrendPoint]
    recent_logs: list[DashboardLogItem]
    recent_incidents: list[DashboardIncidentItem]
