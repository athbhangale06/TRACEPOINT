from types import SimpleNamespace

import pytest
from fastapi import HTTPException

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
