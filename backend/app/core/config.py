from functools import lru_cache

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
    ai_enabled: bool = False
    ai_api_key: str = ""
    ai_api_url: str = "https://api.openai.com/v1/responses"
    ai_model: str = "gpt-4.1-mini"
    ai_timeout_seconds: float = 25.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return one cached settings instance for the process."""
    return Settings()
