from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Agent Memory Kit API"
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = Field(default="/api/v1", pattern=r"^/[^\s]*$")
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/agent_memory",
        description="SQLAlchemy async PostgreSQL connection URL.",
    )
    jwt_secret: SecretStr = Field(min_length=32)
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)
    llm_api_key: SecretStr | None = None
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = Field(default=60.0, gt=0)
    llm_log_requests: bool = False
    memory_extraction_delay_seconds: int = Field(default=15, ge=0)
    memory_worker_poll_seconds: float = Field(default=2.0, gt=0)
    memory_worker_batch_size: int = Field(default=10, ge=1, le=100)
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
