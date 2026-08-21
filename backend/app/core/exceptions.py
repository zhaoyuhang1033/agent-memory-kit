from typing import Any

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class AppError(Exception):
    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: Any | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        self.headers = headers


async def app_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AppError):
        raise exc
    response = ErrorResponse(
        error=ErrorDetail(code=exc.code, message=exc.message, details=exc.details)
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump(mode="json"),
        headers=exc.headers,
    )


async def validation_error_handler(
    _request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise exc
    response = ErrorResponse(
        error=ErrorDetail(
            code="validation_error",
            message="Request validation failed.",
            details=jsonable_encoder(exc.errors()),
        )
    )
    return JSONResponse(status_code=422, content=response.model_dump(mode="json"))


def email_already_registered() -> AppError:
    return AppError(
        status_code=409,
        code="email_already_registered",
        message="An account with this email already exists.",
    )


def invalid_credentials() -> AppError:
    return AppError(
        status_code=401,
        code="invalid_credentials",
        message="Email or password is incorrect.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def authentication_required() -> AppError:
    return AppError(
        status_code=401,
        code="authentication_required",
        message="Bearer authentication is required.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def invalid_token() -> AppError:
    return AppError(
        status_code=401,
        code="invalid_token",
        message="The access token is invalid or expired.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def conversation_not_found() -> AppError:
    return AppError(
        status_code=404,
        code="conversation_not_found",
        message="Conversation was not found.",
    )


def memory_not_found() -> AppError:
    return AppError(
        status_code=404,
        code="memory_not_found",
        message="Memory was not found.",
    )


def invalid_cursor() -> AppError:
    return AppError(
        status_code=400,
        code="invalid_cursor",
        message="The pagination cursor is invalid.",
    )
