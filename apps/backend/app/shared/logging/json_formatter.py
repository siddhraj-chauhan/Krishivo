"""Structured JSON log formatter for production environments."""

import json
import logging
from typing import Any

from opentelemetry import trace

from app.shared.context.context import get_request_context
from app.shared.interfaces.clock import Clock
from app.shared.logging.log_context import get_log_context
from app.shared.utils.clock import SystemClock
from app.shared.utils.redact import redact_sensitive_data


class JSONFormatter(logging.Formatter):
    """JSON log formatter for production environments.

    Generates single-line JSON log messages containing application metadata,
    active telemetry tracing details, and request context tracking details.
    """
    def __init__(self, service: str, environment: str, clock: Clock | None = None):
        super().__init__()
        self.service = service
        self.environment = environment
        self.clock = clock or SystemClock()

    def format(self, record: logging.LogRecord) -> str:
        # Extract active telemetry indicators from OpenTelemetry active span
        trace_id = None
        span_id = None
        span = trace.get_current_span()
        if span and span.get_span_context().is_valid:
            trace_id = trace.format_trace_id(span.get_span_context().trace_id)
            span_id = trace.format_span_id(span.get_span_context().span_id)

        # Retrieve request context details if currently active
        req_ctx = get_request_context()
        request_id = None
        if req_ctx:
            request_id = req_ctx.request_id
            if not trace_id and req_ctx.trace_id:
                trace_id = req_ctx.trace_id
            if not span_id and req_ctx.span_id:
                span_id = req_ctx.span_id

        log_time = self.clock.now()
        log_data: dict[str, Any] = {
            "timestamp": log_time.isoformat(),
            "level": record.levelname,
            "service": self.service,
            "environment": self.environment,
            "request_id": request_id,
            "trace_id": trace_id,
            "span_id": span_id,
            "logger": record.name,
            "module": record.module,
            "message": record.getMessage(),
        }

        # Add exception details if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Merge user-supplied log extra variables
        for k, v in record.__dict__.items():
            if k not in {
                "args", "asctime", "created", "exc_info", "exc_text", "filename",
                "funcName", "levelname", "levelno", "lineno", "module", "msecs",
                "msg", "name", "pathname", "process", "processName",
                "relativeCreated", "stack_info", "thread", "threadName"
            } and k not in log_data:
                log_data[k] = v

        # Merge LogContext variables
        log_context = get_log_context()
        if log_context:
            for k, v in log_context.items():
                if k not in log_data:
                    log_data[k] = v

        # Redact log structure payload
        redacted_data = redact_sensitive_data(log_data)

        return json.dumps(redacted_data)
