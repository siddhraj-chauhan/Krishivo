"""Context manager and contextvars helper for structured logging context."""

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

_log_context: ContextVar[dict[str, Any] | None] = ContextVar(
    "log_context", default=None
)

def get_log_context() -> dict[str, Any]:
    """Retrieve the current structured log context dictionary."""
    val = _log_context.get()
    if val is None:
        val = {}
        _log_context.set(val)
    return val

@contextmanager
def log_context_scope(extra: dict[str, Any]) -> Generator[None]:
    """Context manager to temporarily bind additional metadata parameters.

    Any log statement executed within the context block will output the merged
    metadata fields.
    """
    current = get_log_context()
    token = _log_context.set({**current, **extra})
    try:
        yield
    finally:
        _log_context.reset(token)
