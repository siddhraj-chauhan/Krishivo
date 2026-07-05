from typing import Any, Protocol


class RequestLogger(Protocol):
    """Protocol for logging structured HTTP request/response information."""

    def log_request(
        self,
        method: str,
        path: str,
        status_code: int,
        elapsed_seconds: float,
        log_fields: dict[str, Any],
    ) -> None:
        """Logs structured HTTP request/response metrics."""
        ...
