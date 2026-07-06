"""Shared errors and exception definitions for the application."""

from enum import StrEnum

from app.shared.errors.builders import build_problem_details
from app.shared.errors.exceptions import (
    AppException,
    ConflictError,
    DatabaseConcurrencyError,
    DatabaseConflictError,
    DatabaseConnectionError,
    DatabaseDeadlockError,
    DatabaseException,
    DatabaseSerializationError,
    DatabaseTimeoutError,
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
    DATABASE_ERROR = "database_error"
    DATABASE_CONFLICT = "database_conflict"
    DATABASE_CONNECTION_FAILURE = "database_connection_failure"
    DATABASE_CONCURRENCY_FAILURE = "database_concurrency_failure"


__all__ = [
    "AppException",
    "ConflictError",
    "DatabaseConcurrencyError",
    "DatabaseConflictError",
    "DatabaseConnectionError",
    "DatabaseDeadlockError",
    "DatabaseException",
    "DatabaseSerializationError",
    "DatabaseTimeoutError",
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
