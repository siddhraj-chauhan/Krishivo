"""Console log formatter for local development environment."""

import logging
from typing import Any, ClassVar

from opentelemetry import trace

from app.shared.context.context import get_request_context
from app.shared.interfaces.clock import Clock
from app.shared.logging.log_context import get_log_context
from app.shared.utils.clock import SystemClock
from app.shared.utils.redact import redact_sensitive_data


class ConsoleFormatter(logging.Formatter):
    """Readable log formatter for local development environments.

    Generates clean color-coded output with trace, span, and request-id metadata.
    """

    # ANSI escape color mappings
    COLORS: ClassVar[dict[str, str]] = {
        "DEBUG": "\033[36m",     # Cyan
        "INFO": "\033[32m",      # Green
        "WARNING": "\033[33m",   # Yellow
        "ERROR": "\033[31m",     # Red
        "CRITICAL": "\033[41m",  # Red Background
        "RESET": "\033[0m"
    }

    def __init__(self, clock: Clock | None = None, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.clock = clock or SystemClock()

    def format(self, record: logging.LogRecord) -> str:
        trace_id = None
        span = trace.get_current_span()
        if span and span.get_span_context().is_valid:
            trace_id = trace.format_trace_id(span.get_span_context().trace_id)

        req_ctx = get_request_context()
        request_id = None
        if req_ctx:
            request_id = req_ctx.request_id
            if not trace_id:
                trace_id = req_ctx.trace_id

        # Redact the log message content
        message = redact_sensitive_data(record.getMessage())

        # Construct indicators tag list
        tags = []
        if request_id:
            tags.append(f"req:{request_id[:8]}")
        if trace_id:
            tags.append(f"trace:{trace_id[:8]}")

        # Add custom LogContext items
        log_context = get_log_context()
        if log_context:
            redacted_context = redact_sensitive_data(log_context)
            for k, v in redacted_context.items():
                tags.append(f"{k}:{v}")

        tags_str = f" [{', '.join(tags)}]" if tags else ""

        color = self.COLORS.get(record.levelname, self.COLORS["RESET"])
        reset = self.COLORS["RESET"]
        timestamp = self.clock.now().strftime("%H:%M:%S")

        output = (
            f"{timestamp} {color}{record.levelname:<8}{reset} "
            f"[{record.name}] {message}{tags_str}"
        )

        if record.exc_info:
            output += f"\n{self.formatException(record.exc_info)}"

        return output
