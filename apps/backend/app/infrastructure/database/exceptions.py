"""SQLAlchemy and asyncpg exception translators and mappings."""

import logging
from collections.abc import Callable
from typing import ParamSpec, TypeVar

from sqlalchemy.exc import (
    DBAPIError,
    IntegrityError,
    OperationalError,
    SQLAlchemyError,
    TimeoutError as SqlAlchemyTimeoutError,
)
from sqlalchemy.orm.exc import StaleDataError

from app.shared.errors.exceptions import (
    AppException,
    DatabaseConcurrencyError,
    DatabaseConflictError,
    DatabaseConnectionError,
    DatabaseDeadlockError,
    DatabaseException,
    DatabaseSerializationError,
    DatabaseTimeoutError,
)

logger = logging.getLogger(__name__)

P = ParamSpec("P")
R = TypeVar("R")


def translate_db_exception(exc: Exception) -> AppException:
    """Translates raw SQLAlchemy or database driver exceptions into
    AppException hierarchy.

    Args:
        exc: The raw exception raised during database operations.

    Returns:
        An instance of AppException containing appropriate error code and status.
    """
    if isinstance(exc, AppException):
        return exc

    # 1. Optimistic Locking Concurrency Failures
    if isinstance(exc, StaleDataError):
        logger.warning(f"Database concurrency conflict: {exc}")
        return DatabaseConcurrencyError(
            message="The record was modified or deleted by another transaction.",
            details={"error_detail": str(exc)},
        )

    # 2. Database Integrity Constraints (Unique, FK, Check)
    if isinstance(exc, IntegrityError):
        logger.warning(f"Database integrity violation: {exc}")
        message = "A database integrity constraint was violated."
        # Extract specific database message if possible
        orig_msg = ""
        if exc.orig and hasattr(exc.orig, "args") and exc.orig.args:
            orig_msg = str(exc.orig.args[0])
        elif exc.orig:
            orig_msg = str(exc.orig)

        # Basic parsing for typical PG messages
        details = {}
        orig_msg_lower = orig_msg.lower()
        if "unique constraint" in orig_msg_lower or "duplicate key" in orig_msg_lower:
            message = "A record with the specified attributes already exists."
            details["type"] = "duplicate_key"
        elif "foreign key constraint" in orig_msg_lower:
            message = "Referenced parent or child record was not found."
            details["type"] = "foreign_key"
        elif "check constraint" in orig_msg_lower:
            message = "Field value did not satisfy validation constraints."
            details["type"] = "check_constraint"

        if orig_msg:
            details["raw_detail"] = orig_msg

        return DatabaseConflictError(message=message, details=details)

    # 3. Connection and Operational Failures
    if isinstance(exc, (SqlAlchemyTimeoutError, OperationalError, DBAPIError)):
        orig_exc = getattr(exc, "orig", None)
        orig_msg = str(orig_exc).lower() if orig_exc else str(exc).lower()

        if "timeout" in orig_msg:
            logger.warning(f"Database operation timeout: {exc}")
            return DatabaseTimeoutError(
                message="The database operation timed out.",
                details={"error_detail": str(exc)},
            )

        if "deadlock detected" in orig_msg:
            logger.error(f"Database transaction deadlock: {exc}")
            return DatabaseDeadlockError(
                message="Transaction was aborted due to a deadlock.",
                details={"error_detail": str(exc)},
            )

        if (
            "could not serialize access" in orig_msg
            or "serialization failure" in orig_msg
        ):
            logger.warning(f"Database serialization failure: {exc}")
            return DatabaseSerializationError(
                message="Transaction could not be serialized.",
                details={"error_detail": str(exc)},
            )

        if isinstance(exc, (SqlAlchemyTimeoutError, OperationalError)):
            logger.error(
                f"Database operational/connection failure: {exc}", exc_info=True
            )
            return DatabaseConnectionError(
                message="Failed to establish connection to the database server.",
                details={"error_detail": str(exc)},
            )

        logger.error(f"Database API driver error: {exc}", exc_info=True)
        return DatabaseException(
            message="An error occurred communicating with the database driver.",
            details={"error_detail": str(exc)},
        )

    # 5. Base SQLAlchemy Exception fallback
    if isinstance(exc, SQLAlchemyError):
        logger.error(f"SQLAlchemy persistence error: {exc}", exc_info=True)
        return DatabaseException(
            message="An error occurred while persisting or querying data.",
            details={"error_detail": str(exc)},
        )

    # Fallback for unexpected system errors in database contexts
    logger.error(f"Unexpected error in database block: {exc}", exc_info=True)
    return DatabaseException(
        message="An unexpected system database error occurred.",
        details={"error_detail": str(exc)},
    )


def with_db_translation(func: Callable[P, R]) -> Callable[P, R]:  # noqa: UP047
    """Decorator to automatically translate SQLAlchemy/DB exceptions in functions."""
    import functools
    import inspect

    if inspect.iscoroutinefunction(func):
        @functools.wraps(func)
        async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                return await func(*args, **kwargs)  # type: ignore[no-any-return]
            except Exception as e:
                raise translate_db_exception(e) from e
        return async_wrapper  # type: ignore[return-value]

    @functools.wraps(func)
    def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            raise translate_db_exception(e) from e
    return sync_wrapper
