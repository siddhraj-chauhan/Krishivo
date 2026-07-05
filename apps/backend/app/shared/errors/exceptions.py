"""System-wide standardized exceptions module."""

from typing import Any


class AppException(Exception):
    """Base exception class for all application-specific errors."""

    def __init__(
        self,
        message: str,
        code: str = "internal_server_error",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class DomainException(AppException):
    """Base exception for all domain logic or business rule violations."""

    def __init__(
        self,
        message: str,
        code: str = "domain_error",
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, status_code, details)


class InfrastructureException(AppException):
    """Base exception for all infrastructure and external communication errors."""

    def __init__(
        self,
        message: str,
        code: str = "infrastructure_error",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, status_code, details)


class ValidationError(AppException):
    """Exception raised when client inputs fail schema validation."""

    def __init__(
        self,
        message: str = "Validation failed",
        code: str = "validation_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, 422, details)


class UnauthorizedError(AppException):
    """Exception raised when authorization is missing or invalid."""

    def __init__(
        self,
        message: str = "Unauthorized access",
        code: str = "unauthorized",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, 401, details)


class ForbiddenError(AppException):
    """Exception raised when client lacks permissions to execute an action."""

    def __init__(
        self,
        message: str = "Forbidden resource",
        code: str = "forbidden",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, 403, details)


class NotFoundError(AppException):
    """Exception raised when a requested resource is not found."""

    def __init__(
        self,
        message: str = "Resource not found",
        code: str = "not_found",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, 404, details)


class ConflictError(AppException):
    """Exception raised when a conflict occurs, such as database unique violations."""

    def __init__(
        self,
        message: str = "Resource conflict",
        code: str = "conflict",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, 409, details)
