from collections.abc import Generator
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.log_entry import LogEntry

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False)


def override_get_db() -> Generator[Session, None, None]:
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def setup_function() -> None:
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)


def teardown_module() -> None:
    app.dependency_overrides.clear()


def test_ingests_a_single_structured_log() -> None:
    response = client.post(
        "/api/v1/logs/batch",
        json={
            "logs": [
                {
                    "service_name": "checkout-api",
                    "environment": "production",
                    "severity": "ERROR",
                    "message": "Payment provider request timed out",
                    "occurred_at": "2026-12-29T10:30:00Z",
                    "trace_id": "trace-7f2a",
                    "attributes": {"retry": 2},
                }
            ]
        },
    )

    assert response.status_code == 202
    body = response.json()
    assert body["accepted"] == 1
    assert body["status"] == "accepted"
    assert len(body["log_ids"]) == 1

    with TestSessionLocal() as db:
        saved = db.scalar(select(LogEntry).where(LogEntry.trace_id == "trace-7f2a"))
        assert saved is not None
        assert saved.service_name == "checkout-api"
        assert saved.severity == "ERROR"
        assert saved.attributes == {"retry": 2}


def test_ingests_multiple_logs_in_one_batch() -> None:
    response = client.post(
        "/api/v1/logs/batch",
        json={
            "logs": [
                {"service_name": "auth-api", "severity": "INFO", "message": "User signed in"},
                {"service_name": "auth-api", "severity": "WARNING", "message": "Rate limit nearing threshold"},
            ]
        },
    )

    assert response.status_code == 202
    assert response.json()["accepted"] == 2
    with TestSessionLocal() as db:
        assert len(db.scalars(select(LogEntry)).all()) == 2


def test_rejects_unknown_severity() -> None:
    response = client.post(
        "/api/v1/logs/batch",
        json={"logs": [{"service_name": "auth-api", "severity": "NOTICE", "message": "Unexpected level"}]},
    )
    assert response.status_code == 422


def test_rejects_timezone_naive_timestamp() -> None:
    response = client.post(
        "/api/v1/logs/batch",
        json={
            "logs": [
                {
                    "service_name": "auth-api",
                    "severity": "INFO",
                    "message": "Started",
                    "occurred_at": "2026-12-29T10:30:00",
                }
            ]
        },
    )
    assert response.status_code == 422
