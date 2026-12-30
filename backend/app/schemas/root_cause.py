from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EvidenceFact(BaseModel):
    description: str = Field(min_length=1, max_length=1000)
    evidence_log_ids: list[UUID] = Field(default_factory=list, max_length=25)


class RootCauseHypothesis(BaseModel):
    cause: str = Field(min_length=1, max_length=300)
    explanation: str = Field(min_length=1, max_length=1500)
    confidence: float = Field(ge=0, le=1)
    evidence_log_ids: list[UUID] = Field(default_factory=list, max_length=25)


class RecommendedAction(BaseModel):
    action: str = Field(min_length=1, max_length=1000)
    priority: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"
    evidence_log_ids: list[UUID] = Field(default_factory=list, max_length=25)


class RootCauseAnalysisCreate(BaseModel):
    summary: str = Field(min_length=1, max_length=2000)
    observed_facts: list[EvidenceFact] = Field(default_factory=list, max_length=20)
    hypotheses: list[RootCauseHypothesis] = Field(default_factory=list, max_length=10)
    recommended_actions: list[RecommendedAction] = Field(default_factory=list, max_length=15)
    limitations: list[str] = Field(default_factory=list, max_length=20)


class RootCauseAnalysisRead(RootCauseAnalysisCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    incident_id: UUID
    provider: str
    model: str
    generated_at: datetime


class RootCauseAnalysisList(BaseModel):
    items: list[RootCauseAnalysisRead]
    total: int
