from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

Password = Annotated[str, Field(min_length=8, max_length=128)]
LoginPassword = Annotated[str, Field(max_length=128)]


def normalize_email(value: object) -> object:
    if isinstance(value, str):
        return value.strip().lower()
    return value


class UserRegister(BaseModel):
    email: EmailStr
    password: Password

    _normalize_email = field_validator("email", mode="before")(normalize_email)


class UserLogin(BaseModel):
    email: EmailStr
    password: LoginPassword

    _normalize_email = field_validator("email", mode="before")(normalize_email)


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
