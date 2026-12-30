from functools import lru_cache

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from TRACEPOINT-prefixed environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="TRACEPOINT_",
        case_sensitive=False,
        extra="ignore",
    )

    environment: str = "development"
    cors_origins: str = "http://localhost:3000"
    database_url: str = "postgresql+psycopg://tracepoint:tracepoint@localhost:5432/tracepoint"
    ingest_api_key: str = ""
    ai_enabled: bool = False
    ai_api_key: str = ""
    ai_api_url: str = "https://api.openai.com/v1/responses"
    ai_model: str = "gpt-4.1-mini"
    ai_timeout_seconds: float = 25.0
    aws_region: str = Field(
        default="ap-south-1",
        validation_alias=AliasChoices("TRACEPOINT_AWS_REGION", "AWS_REGION"),
    )
    s3_bucket: str = Field(
        default="",
        validation_alias=AliasChoices("TRACEPOINT_S3_BUCKET", "S3_BUCKET"),
    )

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.environment.lower() in {"production", "prod"}:
            if not self.ingest_api_key.strip():
                raise ValueError("TRACEPOINT_INGEST_API_KEY must be configured in production")
            if not self.cors_origin_list or "*" in self.cors_origin_list:
                raise ValueError("Production CORS origins must be explicitly configured")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return one cached settings instance for the process."""
    return Settings()
