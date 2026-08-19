import pytest
from pydantic import ValidationError

from app.schemas.auth import UserLogin, UserRegister


def test_register_normalizes_email() -> None:
    data = UserRegister(email="  USER@Example.COM ", password="password123")

    assert str(data.email) == "user@example.com"


def test_register_rejects_short_password() -> None:
    with pytest.raises(ValidationError):
        UserRegister(email="user@example.com", password="short")


def test_login_does_not_apply_registration_minimum() -> None:
    data = UserLogin(email="user@example.com", password="short")

    assert data.password == "short"
