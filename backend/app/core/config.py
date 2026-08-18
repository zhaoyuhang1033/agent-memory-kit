from functools import lru_cache
from typing import Literal

from pydantic import Field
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


@lru_cache
def get_settings() -> Settings:
    return Settings()
