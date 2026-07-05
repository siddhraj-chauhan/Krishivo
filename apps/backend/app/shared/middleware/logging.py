"""Middleware for central HTTP request/response logging."""

import logging
import time
from collections.abc import MutableMapping
from typing import Any
from urllib.parse import parse_qsl

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.shared.context.context import get_request_context
from app.shared.interfaces.request_logger import RequestLogger
from app.shared.utils.redact import redact_sensitive_data


class StandardRequestLogger(RequestLogger):
    """Standard request logger that delegates to Python's logging module."""

    def __init__(self, logger_name: str = "krishivo.request") -> None:
        self.logger = logging.getLogger(logger_name)

    def log_request(
        self,
        method: str,
        path: str,
        status_code: int,
        elapsed_seconds: float,
        log_fields: dict[str, Any],
    ) -> None:
        self.logger.info(
            f"HTTP {method} {path} finished with status "
            f"{status_code} in {elapsed_seconds:.4f}s",
            extra=log_fields,
        )


class RequestLoggingMiddleware:
    """ASGIMiddleware that logs HTTP request/response metadata.

    Excludes sensitive header keys and ensures no multipart or binary request
    bodies are logged or loaded to prevent performance/memory leakage.
    """

    def __init__(
        self,
        app: ASGIApp,
        request_logger: RequestLogger | None = None,
    ) -> None:
        self.app = app
        self.request_logger = request_logger or StandardRequestLogger()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start_time = time.perf_counter()
        headers = Headers(scope=scope)
        method = scope.get("method", "")
        path = scope.get("path", "")

        # 1. Check Content-Type for binary/multipart payloads
        content_type = headers.get("content-type", "")
        is_binary_or_multipart = (
            "multipart" in content_type
            or "octet-stream" in content_type
            or any(
                t in content_type
                for t in ["zip", "image/", "audio/", "video/", "pdf"]
            )
        )

        # 2. Extract and redact headers
        redacted_headers = redact_sensitive_data(dict(headers))

        # 3. Extract and redact query parameters
        query_string = scope.get("query_string", b"").decode("utf-8")
        query_params = dict(parse_qsl(query_string))
        redacted_query = redact_sensitive_data(query_params)

        client = scope.get("client")
        client_ip = client[0] if client else "unknown"
        user_agent = headers.get("user-agent", "")

        status_code = [500]  # Fallback code

        async def send_wrapper(message: MutableMapping[str, Any]) -> None:
            if message["type"] == "http.response.start":
                status_code[0] = message.get("status", 200)
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            elapsed_seconds = time.perf_counter() - start_time
            ctx = get_request_context()

            # Construct structured telemetry fields for logging
            log_fields = {
                "request_id": ctx.request_id if ctx else "unknown",
                "correlation_id": ctx.correlation_id if ctx else "unknown",
                "trace_id": ctx.trace_id if ctx else "unknown",
                "span_id": ctx.span_id if ctx else "unknown",
                "method": method,
                "path": path,
                "query_params": redacted_query,
                "headers": redacted_headers,
                "status_code": status_code[0],
                "execution_time_seconds": elapsed_seconds,
                "execution_time_ms": elapsed_seconds * 1000.0,
                "client_ip": client_ip,
                "user_agent": user_agent,
                "is_binary_or_multipart": is_binary_or_multipart,
            }

            self.request_logger.log_request(
                method=method,
                path=path,
                status_code=status_code[0],
                elapsed_seconds=elapsed_seconds,
                log_fields=log_fields,
            )
