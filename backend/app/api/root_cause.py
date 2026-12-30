from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.incident import Incident
from app.models.root_cause_analysis import RootCauseAnalysis
from app.schemas.root_cause import RootCauseAnalysisList, RootCauseAnalysisRead
from app.services.root_cause import analysis_read, analyze_incident, latest_analysis

router = APIRouter(prefix="/incidents", tags=["Root-cause analysis"])


@router.post(
    "/{incident_id}/analysis",
    response_model=RootCauseAnalysisRead,
    summary="Generate evidence-backed root-cause analysis",
)
def create_analysis(incident_id: UUID, db: Session = Depends(get_db)) -> RootCauseAnalysisRead:
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return analysis_read(analyze_incident(db, incident))


@router.get(
    "/{incident_id}/analysis/latest",
    response_model=RootCauseAnalysisRead,
    summary="Get the latest root-cause analysis",
)
def get_latest_analysis(incident_id: UUID, db: Session = Depends(get_db)) -> RootCauseAnalysisRead:
    if db.get(Incident, incident_id) is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    record = latest_analysis(db, incident_id)
    if record is None:
        raise HTTPException(status_code=404, detail="No analysis has been generated")
    return analysis_read(record)


@router.get(
    "/{incident_id}/analysis",
    response_model=RootCauseAnalysisList,
    summary="List root-cause analysis history",
)
def list_analysis(
    incident_id: UUID,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    db: Session = Depends(get_db),
) -> RootCauseAnalysisList:
    if db.get(Incident, incident_id) is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    total = db.scalar(
        select(func.count()).select_from(RootCauseAnalysis).where(RootCauseAnalysis.incident_id == incident_id)
    ) or 0
    records = db.scalars(
        select(RootCauseAnalysis)
        .where(RootCauseAnalysis.incident_id == incident_id)
        .order_by(RootCauseAnalysis.generated_at.desc())
        .limit(limit)
    ).all()
    return RootCauseAnalysisList(items=[analysis_read(item) for item in records], total=total)
