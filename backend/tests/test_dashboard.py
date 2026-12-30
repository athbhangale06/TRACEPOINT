from datetime import datetime, timedelta, timezone

from app.models.incident import Incident
from app.models.log_entry import LogEntry
from tests.conftest import TestSessionLocal, client


def test_dashboard_is_empty_without_real_records() -> None:
    response = client.get("/api/v1/dashboard/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["total_logs"] == 0
    assert body["error_logs"] == 0
    assert body["services"] == []
    assert body["recent_logs"] == []
    assert body["recent_incidents"] == []
    assert all(value == 0 for value in body["incident_counts"].values())


def test_dashboard_aggregates_logs_and_service_activity() -> None:
    now = datetime.now(timezone.utc)
    records = [
        LogEntry(service_name="checkout-api", environment="production", severity="ERROR",
                 message="Payment timed out", occurred_at=now - timedelta(minutes=3), attributes={}),
        LogEntry(service_name="checkout-api", environment="production", severity="INFO",
                 message="Cart created", occurred_at=now - timedelta(minutes=2), attributes={}),
        LogEntry(service_name="auth-api", environment="staging", severity="CRITICAL",
                 message="Authentication database unavailable", occurred_at=now - timedelta(minutes=1), attributes={}),
    ]
    with TestSessionLocal() as db:
        db.add_all(records)
        db.commit()

    body = client.get("/api/v1/dashboard/overview").json()
    assert body["total_logs"] == 3
    assert body["error_logs"] == 2
    assert body["error_rate_percent"] == 66.67
    assert body["severity_counts"] == {"ERROR": 1, "INFO": 1, "CRITICAL": 1}
    assert len(body["services"]) == 2
    checkout = next(item for item in body["services"] if item["service_name"] == "checkout-api")
    assert checkout["total_logs"] == 2
    assert checkout["error_logs"] == 1
    assert sum(point["total_logs"] for point in body["trend"]) == 3


def test_dashboard_counts_incidents_by_lifecycle_status() -> None:
    now = datetime.now(timezone.utc)
    with TestSessionLocal() as db:
        db.add_all([
            Incident(
                correlation_key="dash-open", detection_type="RECURRING_ERROR",
                title="Repeated checkout error", summary="Repeated payment timeout",
                service_name="checkout-api", environment="production", severity="ERROR",
                status="OPEN", occurrences=3, first_seen=now, last_seen=now, metadata_json={},
            ),
            Incident(
                correlation_key="dash-ack", detection_type="ERROR_VOLUME_SPIKE",
                title="Authentication error spike", summary="Error volume increased",
                service_name="auth-api", environment="production", severity="CRITICAL",
                status="ACKNOWLEDGED", occurrences=8, first_seen=now, last_seen=now, metadata_json={},
            ),
        ])
        db.commit()

    body = client.get("/api/v1/dashboard/overview").json()
    assert body["incident_counts"]["OPEN"] == 1
    assert body["incident_counts"]["ACKNOWLEDGED"] == 1
    assert body["incident_counts"]["RESOLVED"] == 0


def test_dashboard_rejects_invalid_time_window() -> None:
    response = client.get("/api/v1/dashboard/overview?window_hours=0")
    assert response.status_code == 422
