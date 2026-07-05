"""Shared errors and exception definitions for the application."""

from enum import StrEnum

from app.shared.errors.builders import build_problem_details
from app.shared.errors.exceptions import (
    AppException,
    ConflictError,
    DomainException,
    ForbiddenError,
    InfrastructureException,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from app.shared.errors.problem_details import ProblemDetails


class ErrorCode(StrEnum):
    """Standardized error codes for application-wide consistency."""
    UNAUTHORIZED = "unauthorized"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    VALIDATION_ERROR = "validation_error"
    INTERNAL_SERVER_ERROR = "internal_server_error"
    INFRASTRUCTURE_ERROR = "infrastructure_error"


__all__ = [
    "AppException",
    "ConflictError",
    "DomainException",
    "ErrorCode",
    "ForbiddenError",
    "InfrastructureException",
    "NotFoundError",
    "ProblemDetails",
    "UnauthorizedError",
    "ValidationError",
    "build_problem_details",
]
