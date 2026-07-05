"""RequestContext Middleware for parsing/injecting request tracking IDs."""

import time
from collections.abc import MutableMapping
from typing import Any

from opentelemetry import trace
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Receive, Scope, Send

from app.shared.context.context import (
    CorrelationContext,
    RequestContext,
    RequestContextManager,
)
from app.shared.http import (
    X_CORRELATION_ID,
    X_REQUEST_ID,
    X_RESPONSE_TIME,
)
from app.shared.interfaces.clock import Clock
from app.shared.interfaces.id_generator import (
    CorrelationIdGenerator,
    RequestIdGenerator,
)
from app.shared.utils.clock import SystemClock


class RequestContextMiddleware:
    """ASGIMiddleware responsible for managing the RequestContext life cycle.

    Extracts or generates X-Request-ID and X-Correlation-ID correlation headers.
    Binds thread/task-local context propagation using RequestContextManager.
    """

    def __init__(
        self,
        app: ASGIApp,
        request_id_generator: RequestIdGenerator,
        correlation_id_generator: CorrelationIdGenerator,
        clock: Clock | None = None,
    ) -> None:
        self.app = app
        self.request_id_generator = request_id_generator
        self.correlation_id_generator = correlation_id_generator
        self.clock = clock or SystemClock()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        monotonic_start = time.perf_counter()
        request_started_at = self.clock.now().isoformat()
        headers = Headers(scope=scope)

        # 1. Parse or generate tracking IDs
        req_id = headers.get(X_REQUEST_ID.lower())
        if not req_id:
            req_id = self.request_id_generator.generate()

        corr_id = headers.get(X_CORRELATION_ID.lower())
        if not corr_id:
            corr_id = self.correlation_id_generator.generate()

        # 2. Extract OpenTelemetry Trace and Span context if active
        trace_id = None
        span_id = None
        span = trace.get_current_span()
        if span and span.get_span_context().is_valid:
            trace_id = trace.format_trace_id(span.get_span_context().trace_id)
            span_id = trace.format_span_id(span.get_span_context().span_id)

        correlation = CorrelationContext(
            request_id=req_id,
            correlation_id=corr_id,
            trace_id=trace_id,
            span_id=span_id,
        )

        # 3. Extract client IP and user agent
        client = scope.get("client")
        client_ip = client[0] if client else None

        user_agent = None
        for k, v in scope.get("headers", []):
            if k == b"user-agent":
                user_agent = v.decode("latin1")
                break

        # 4. Instantiate and bind RequestContext
        context = RequestContext.create(
            correlation=correlation,
            client_ip=client_ip,
            user_agent=user_agent,
            request_method=scope.get("method"),
            request_path=scope.get("path"),
            request_started_at=request_started_at,
            monotonic_start=monotonic_start,
        )

        token = RequestContextManager.set(context)

        async def send_wrapper(message: MutableMapping[str, Any]) -> None:
            if message["type"] == "http.response.start":
                response_headers = MutableHeaders(scope=message)
                response_headers[X_REQUEST_ID] = req_id
                response_headers[X_CORRELATION_ID] = corr_id

                # Expose monotonic request execution duration
                elapsed = time.perf_counter() - monotonic_start
                response_headers[X_RESPONSE_TIME] = f"{elapsed:.4f}s"
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            RequestContextManager.clear()
            RequestContextManager.reset(token)
