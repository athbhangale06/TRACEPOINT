from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models.log_entry import LogEntry
from tests.test_log_ingestion import TestSessionLocal

client = TestClient(app)


def setup_function() -> None:
    with TestSessionLocal() as db:
        db.query(LogEntry).delete()
        db.commit()


def seed_logs() -> None:
    records = [
        LogEntry(
            service_name="checkout-api",
            environment="production",
            severity="ERROR",
            message="Payment provider timed out",
            occurred_at=datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc),
            trace_id="trace-payment-1",
            attributes={"retry": 2},
        ),
        LogEntry(
            service_name="auth-api",
            environment="staging",
            severity="WARNING",
            message="Login rate limit approaching",
            occurred_at=datetime(2026, 12, 30, 9, 0, tzinfo=timezone.utc),
            trace_id="trace-auth-2",
            attributes={},
        ),
        LogEntry(
            service_name="checkout-api",
            environment="production",
            severity="INFO",
            message="Cart created",
            occurred_at=datetime(2026, 12, 30, 8, 0, tzinfo=timezone.utc),
            attributes={},
        ),
    ]
    with TestSessionLocal() as db:
        db.add_all(records)
        db.commit()


def test_lists_logs_newest_first() -> None:
    seed_logs()
    response = client.get("/api/v1/logs")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 3
    assert body["items"][0]["message"] == "Payment provider timed out"


def test_filters_by_service_and_severity() -> None:
    seed_logs()
    response = client.get(
        "/api/v1/logs",
        params={"service_name": "checkout-api", "severity": "ERROR"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["trace_id"] == "trace-payment-1"


def test_search_matches_message_and_trace_id() -> None:
    seed_logs()
    response = client.get("/api/v1/logs", params={"q": "trace-auth"})
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["service_name"] == "auth-api"


def test_log_list_pagination_returns_total_count() -> None:
    seed_logs()
    response = client.get("/api/v1/logs", params={"limit": 1, "offset": 1})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert body["limit"] == 1
    assert body["offset"] == 1
    assert len(body["items"]) == 1


def test_rejects_invalid_severity_filter() -> None:
    response = client.get("/api/v1/logs", params={"severity": "NOTICE"})
    assert response.status_code == 422


def test_rejects_invalid_time_range() -> None:
    response = client.get(
        "/api/v1/logs",
        params={
            "start_time": "2026-12-30T11:00:00Z",
            "end_time": "2026-12-30T10:00:00Z",
        },
    )
    assert response.status_code == 422
