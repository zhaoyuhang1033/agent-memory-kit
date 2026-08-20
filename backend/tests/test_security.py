import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://user:password@localhost/database",
        jwt_secret="test-secret-that-is-at-least-32-characters-long",
    )


def test_password_is_hashed_and_verified() -> None:
    encoded = hash_password("correct horse battery staple")

    assert encoded != "correct horse battery staple"
    assert verify_password("correct horse battery staple", encoded)
    assert not verify_password("wrong password", encoded)


def test_password_hash_uses_a_random_salt() -> None:
    first = hash_password("same-password")
    second = hash_password("same-password")

    assert first != second


def test_access_token_round_trip(settings: Settings) -> None:
    user_id = uuid.uuid4()

    token = create_access_token(user_id, settings)

    assert decode_access_token(token, settings) == user_id


def test_tampered_access_token_is_rejected(settings: Settings) -> None:
    token = create_access_token(uuid.uuid4(), settings)
    header, payload, signature = token.split(".")
    index = len(signature) // 2
    replacement = "a" if signature[index] != "a" else "b"
    tampered_signature = f"{signature[:index]}{replacement}{signature[index + 1:]}"

    with pytest.raises(AppError, match="invalid or expired"):
        decode_access_token(f"{header}.{payload}.{tampered_signature}", settings)


def test_expired_access_token_is_rejected(settings: Settings) -> None:
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "type": "access",
            "iat": now - timedelta(minutes=2),
            "exp": now - timedelta(minutes=1),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(AppError, match="invalid or expired"):
        decode_access_token(token, settings)


def test_wrong_token_type_is_rejected(settings: Settings) -> None:
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "type": "refresh",
            "iat": now,
            "exp": now + timedelta(minutes=1),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(AppError, match="invalid or expired"):
        decode_access_token(token, settings)


def test_token_missing_required_claim_is_rejected(settings: Settings) -> None:
    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": str(uuid.uuid4()), "type": "access", "exp": now + timedelta(minutes=1)},
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(AppError, match="invalid or expired"):
        decode_access_token(token, settings)
