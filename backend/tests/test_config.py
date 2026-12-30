import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_requires_ingestion_key() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="production", cors_origins="https://tracepoint.example.com")


def test_production_rejects_wildcard_cors() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            ingest_api_key="long-secret",
            cors_origins="*",
        )


def test_production_accepts_explicit_origin_and_key() -> None:
    settings = Settings(
        environment="production",
        ingest_api_key="long-secret",
        cors_origins="https://tracepoint.example.com",
    )
    assert settings.cors_origin_list == ["https://tracepoint.example.com"]
