from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.models.incident import Incident, IncidentEvidence
from app.models.log_entry import LogEntry
from app.models.root_cause_analysis import RootCauseAnalysis
from tests.conftest import TestSessionLocal, client


def create_incident_with_logs(messages: list[str] | None = None) -> tuple[str, list[str]]:
    db = TestSessionLocal()
    incident_id = uuid4()
    incident = Incident(
        id=incident_id,
        correlation_key=f"test:{incident_id}",
        detection_type="RECURRING_ERROR",
        title="Recurring error in payments-api",
        summary="Repeated payment errors were observed.",
        service_name="payments-api",
        environment="test",
        severity="ERROR",
        status="OPEN",
        occurrences=len(messages or ["database connection timed out"]),
        first_seen=datetime.now(timezone.utc) - timedelta(minutes=3),
        last_seen=datetime.now(timezone.utc),
        metadata_json={},
    )
    db.add(incident)
    db.flush()
    log_ids = []
    for index, message in enumerate(messages or ["database connection timed out"]):
        log = LogEntry(
            id=uuid4(),
            service_name="payments-api",
            environment="test",
            severity="ERROR",
            message=message,
            occurred_at=datetime.now(timezone.utc) - timedelta(minutes=index),
            attributes={},
        )
        db.add(log)
        db.flush()
        db.add(IncidentEvidence(incident_id=incident_id, log_id=log.id))
        log_ids.append(str(log.id))
    db.commit()
    db.close()
    return str(incident_id), log_ids


def test_analysis_uses_local_fallback_when_provider_is_not_enabled(monkeypatch) -> None:
    monkeypatch.setenv("TRACEPOINT_AI_ENABLED", "false")
    from app.core.config import get_settings
    get_settings.cache_clear()
    incident_id, log_ids = create_incident_with_logs(["database connection timed out"])
    try:
        response = client.post(f"/api/v1/incidents/{incident_id}/analysis")
        assert response.status_code == 200
        data = response.json()
        assert data["provider"] == "local_rules"
        assert data["hypotheses"][0]["evidence_log_ids"] == log_ids
        assert data["limitations"]
    finally:
        get_settings.cache_clear()


def test_analysis_is_persisted_and_latest_can_be_retrieved() -> None:
    incident_id, _ = create_incident_with_logs(["connection refused by inventory service"])
    generated = client.post(f"/api/v1/incidents/{incident_id}/analysis")
    assert generated.status_code == 200
    latest = client.get(f"/api/v1/incidents/{incident_id}/analysis/latest")
    assert latest.status_code == 200
    assert latest.json()["id"] == generated.json()["id"]


def test_analysis_history_is_empty_until_requested() -> None:
    incident_id, _ = create_incident_with_logs()
    response = client.get(f"/api/v1/incidents/{incident_id}/analysis")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


def test_analysis_for_unknown_incident_returns_404() -> None:
    response = client.post(f"/api/v1/incidents/{uuid4()}/analysis")
    assert response.status_code == 404


def test_local_analysis_does_not_claim_confirmed_root_cause() -> None:
    incident_id, _ = create_incident_with_logs(["unexpected application error"])
    response = client.post(f"/api/v1/incidents/{incident_id}/analysis")
    assert response.status_code == 200
    data = response.json()
    assert "hypotheses" in data
    assert "not confirmed" in data["summary"].lower()
