from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from tests.conftest import client

import app.core.security as security


def test_ingestion_key_is_optional_in_development(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(environment="development", ingest_api_key=""),
    )
    assert security.require_ingestion_key(None) is None


def test_ingestion_key_is_required_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(environment="development", ingest_api_key="secret-value"),
    )
    with pytest.raises(HTTPException) as error:
        security.require_ingestion_key("incorrect")
    assert error.value.status_code == 401
    assert security.require_ingestion_key("secret-value") is None


def test_production_rejects_unconfigured_ingestion(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(environment="production", ingest_api_key=""),
    )
    with pytest.raises(HTTPException) as error:
        security.require_ingestion_key(None)
    assert error.value.status_code == 503



def test_log_ingestion_requires_configured_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(environment="production", ingest_api_key="deployment-secret"),
    )
    payload = {
        "logs": [{
            "service_name": "secure-service",
            "environment": "production",
            "severity": "INFO",
            "message": "Application started",
            "occurred_at": "2026-12-30T10:00:00Z",
        }]
    }
    denied = client.post("/api/v1/logs/batch", json=payload)
    assert denied.status_code == 401
    accepted = client.post(
        "/api/v1/logs/batch",
        json=payload,
        headers={"X-Tracepoint-API-Key": "deployment-secret"},
    )
    assert accepted.status_code == 202


def test_api_sets_security_headers() -> None:
    response = client.get("/api/v1/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"
