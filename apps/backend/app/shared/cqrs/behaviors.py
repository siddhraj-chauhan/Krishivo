"""CQRS Pipeline behaviors."""

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from app.shared.cqrs.abstractions import Command, Query

logger = logging.getLogger(__name__)

# Base interfaces for behaviors (middlewares)

async def logging_behavior(
    request: Command[Any] | Query[Any],
    next_step: Callable[[], Awaitable[Any]]
) -> Any:
    """Logs the execution of CQRS handlers."""
    request_name = type(request).__name__
    logger.info(f"Executing {request_name}")
    try:
        result = await next_step()
        logger.info(f"Successfully executed {request_name}")
        return result
    except Exception as e:
        logger.error(f"Error executing {request_name}: {e}", exc_info=True)
        raise

async def validation_behavior(
    _request: Command[Any] | Query[Any],
    next_step: Callable[[], Awaitable[Any]]
) -> Any:
    """Placeholder for validation behavior."""
    return await next_step()

async def metrics_behavior(
    _request: Command[Any] | Query[Any],
    next_step: Callable[[], Awaitable[Any]]
) -> Any:
    """Placeholder for metrics behavior."""
    return await next_step()

async def authorization_behavior(
    _request: Command[Any] | Query[Any],
    next_step: Callable[[], Awaitable[Any]]
) -> Any:
    """Placeholder for authorization behavior."""
    return await next_step()

async def transaction_behavior(
    _request: Command[Any] | Query[Any],
    next_step: Callable[[], Awaitable[Any]]
) -> Any:
    """Placeholder for transactional behavior (UnitOfWork wrapping)."""
    return await next_step()
