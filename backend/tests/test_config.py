import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_use_expected_defaults() -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://user:password@localhost/database",
        jwt_secret="test-secret-that-is-at-least-32-characters-long",
    )

    assert settings.api_v1_prefix == "/api/v1"
    assert settings.app_env == "development"


def test_api_prefix_must_start_with_slash() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            api_v1_prefix="api/v1",
            database_url="postgresql+asyncpg://user:password@localhost/database",
            jwt_secret="test-secret-that-is-at-least-32-characters-long",
        )


def test_jwt_secret_must_be_at_least_32_characters() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="postgresql+asyncpg://user:password@localhost/database",
            jwt_secret="too-short",
        )
