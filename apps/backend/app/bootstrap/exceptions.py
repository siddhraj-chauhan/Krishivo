"""Bootstrap module to register standard global exception handlers."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError as PydanticValidationError
from starlette.exceptions import HTTPException

from app.shared.errors.exceptions import AppException
from app.shared.errors.handlers import (
    app_exception_handler,
    http_exception_handler,
    pydantic_validation_exception_handler,
    request_validation_exception_handler,
    unexpected_exception_handler,
)


def register_exception_handlers(app: FastAPI) -> None:
    """Configures global error interception mapping exceptions to RFC 9457."""
    app.add_exception_handler(AppException, app_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(
        RequestValidationError, request_validation_exception_handler  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        PydanticValidationError, pydantic_validation_exception_handler  # type: ignore[arg-type]
    )
    app.add_exception_handler(HTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unexpected_exception_handler)
