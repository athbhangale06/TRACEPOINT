from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.models.incident import Incident, IncidentEvidence
from app.models.log_entry import LogEntry
from tests.conftest import TestSessionLocal, client


def add_error_logs(count: int = 3) -> list[LogEntry]:
    db = TestSessionLocal()
    logs = [
        LogEntry(
            id=uuid4(),
            service_name="checkout-api",
            environment="production",
            severity="ERROR",
            message="Payment provider timed out for request 123",
            occurred_at=datetime.now(timezone.utc) - timedelta(minutes=2 + index),
            attributes={},
        )
        for index in range(count)
    ]
    db.add_all(logs)
    db.commit()
    ids = [item.id for item in logs]
    db.close()
    return ids


def test_sync_creates_incident_from_detection_evidence() -> None:
    log_ids = add_error_logs()
    response = client.post("/api/v1/incidents/sync")
    assert response.status_code == 200
    data = response.json()
    assert data["created"] == 1
    assert data["evaluated_detections"] >= 1
    incident = data["incidents"][0]
    assert incident["status"] == "OPEN"
    assert incident["occurrences"] == 3

    detail = client.get(f"/api/v1/incidents/{incident['id']}")
    assert detail.status_code == 200
    assert {item["log_id"] for item in detail.json()["evidence"]} == {str(item) for item in log_ids}


def test_sync_is_idempotent_and_only_adds_new_evidence() -> None:
    add_error_logs()
    first = client.post("/api/v1/incidents/sync").json()
    second = client.post("/api/v1/incidents/sync").json()
    assert first["created"] == 1
    assert second["created"] == 0
    assert second["updated"] >= 1
    assert second["linked_evidence"] == 0
    assert len(client.get(f"/api/v1/incidents/{first['incidents'][0]['id']}").json()["evidence"]) == 3


def test_incident_status_lifecycle() -> None:
    add_error_logs()
    incident = client.post("/api/v1/incidents/sync").json()["incidents"][0]
    incident_id = incident["id"]

    acknowledged = client.patch(
        f"/api/v1/incidents/{incident_id}/status", json={"status": "ACKNOWLEDGED"}
    )
    assert acknowledged.status_code == 200
    assert acknowledged.json()["status"] == "ACKNOWLEDGED"
    assert acknowledged.json()["acknowledged_at"] is not None

    resolved = client.patch(
        f"/api/v1/incidents/{incident_id}/status", json={"status": "RESOLVED"}
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "RESOLVED"
    assert resolved.json()["resolved_at"] is not None


def test_invalid_incident_transition_is_rejected() -> None:
    add_error_logs()
    incident = client.post("/api/v1/incidents/sync").json()["incidents"][0]
    incident_id = incident["id"]
    client.patch(f"/api/v1/incidents/{incident_id}/status", json={"status": "RESOLVED"})
    response = client.patch(
        f"/api/v1/incidents/{incident_id}/status", json={"status": "ACKNOWLEDGED"}
    )
    assert response.status_code == 409


def test_incident_list_filters_status_and_service() -> None:
    add_error_logs()
    incident = client.post("/api/v1/incidents/sync").json()["incidents"][0]
    response = client.get(
        "/api/v1/incidents",
        params={"status": "OPEN", "service_name": "checkout-api"},
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == incident["id"]


def test_missing_incident_returns_404() -> None:
    response = client.get(f"/api/v1/incidents/{uuid4()}")
    assert response.status_code == 404


def test_sync_with_no_logs_creates_nothing() -> None:
    response = client.post("/api/v1/incidents/sync")
    assert response.status_code == 200
    assert response.json()["created"] == 0
    assert response.json()["incidents"] == []
