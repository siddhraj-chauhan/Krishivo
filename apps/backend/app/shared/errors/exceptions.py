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


class DatabaseException(InfrastructureException):
    """Base exception for all database-related errors."""

    def __init__(
        self,
        message: str = "Database error occurred",
        code: str = "database_error",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, status_code, details)


class DatabaseConflictError(ConflictError):
    """Raised when database unique/integrity constraints are violated."""

    def __init__(
        self,
        message: str = "Database resource conflict",
        code: str = "database_conflict",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, details)


class DatabaseTimeoutError(DatabaseException):
    """Raised when a database operation times out."""

    def __init__(
        self,
        message: str = "Database operation timed out",
        code: str = "database_timeout",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, 504, details)


class DatabaseDeadlockError(DatabaseException):
    """Raised when a database deadlock is detected."""

    def __init__(
        self,
        message: str = "Database transaction deadlock detected",
        code: str = "database_deadlock",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, 500, details)


class DatabaseSerializationError(DatabaseException):
    """Raised on transaction serialization failures."""

    def __init__(
        self,
        message: str = "Database transaction serialization failed",
        code: str = "database_serialization_failure",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, 500, details)


class DatabaseConnectionError(DatabaseException):
    """Raised when connection to the database fails."""

    def __init__(
        self,
        message: str = "Database connection failed",
        code: str = "database_connection_failure",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, 500, details)


class DatabaseConcurrencyError(ConflictError):
    """Raised on optimistic locking / concurrency check failures."""

    def __init__(
        self,
        message: str = (
            "Stale data detected. Resource has been modified by another process."
        ),
        code: str = "database_concurrency_failure",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code, details)

