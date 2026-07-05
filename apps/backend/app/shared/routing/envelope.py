"""Custom Route class for automatic response wrapping."""

import json
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.responses import (
    FileResponse,
    HTMLResponse,
    PlainTextResponse,
    RedirectResponse,
    StreamingResponse,
)

from app.shared.context.context import get_request_context
from app.shared.interfaces.clock import Clock
from app.shared.utils.clock import SystemClock


class APIEnvelopeRoute(APIRoute):
    """Custom APIRoute strategy that wraps successful API JSON responses.

    Envelops standard responses into the Krishivo API Success Envelope
    containing success, data, and meta (with apiVersion, schemaVersion,
    timestamp, requestId, correlationId, traceId, and executionTime).
    """

    def __init__(self, *args: Any, clock: Clock | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.clock = clock or SystemClock()

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            response = await original_route_handler(request)

            # Explicitly bypass non-JSON response classes
            if isinstance(
                response,
                (
                    StreamingResponse,
                    FileResponse,
                    PlainTextResponse,
                    HTMLResponse,
                    RedirectResponse,
                ),
            ):
                return response

            content_type = response.headers.get("content-type", "")
            # Only wrap successful 2xx responses containing JSON media type
            if "application/json" in content_type and 200 <= response.status_code < 300:
                try:
                    body_bytes = response.body
                    body = json.loads(bytes(body_bytes).decode("utf-8"))

                    # Prevent double wrapping
                    if isinstance(body, dict) and "success" in body and "data" in body:
                        return response
                    # Do not wrap RFC 9457 Problem Details responses
                    if isinstance(body, dict) and "status" in body and "type" in body:
                        return response

                    ctx = get_request_context()
                    req_id = ctx.request_id if ctx else "unknown"
                    corr_id = ctx.correlation_id if ctx else "unknown"
                    trace_id = ctx.trace_id if ctx else None
                    exec_time = f"{ctx.elapsed_seconds:.4f}s" if ctx else "0.0000s"

                    meta = {
                        "apiVersion": "v1",
                        "schemaVersion": "1.0.0",
                        "timestamp": self.clock.now().isoformat(),
                        "requestId": req_id,
                        "correlationId": corr_id,
                        "traceId": trace_id,
                        "executionTime": exec_time,
                    }
                    data = body

                    # If the response already defined data/meta structures,
                    # preserve and merge them.
                    if isinstance(body, dict) and "data" in body and "meta" in body:
                        if isinstance(body["meta"], dict):
                            meta.update(body["meta"])
                        else:
                            meta["custom"] = body["meta"]
                        data = body["data"]

                    wrapped_body = {
                        "success": True,
                        "data": data,
                        "meta": meta,
                    }

                    # Rebuild response keeping headers and status
                    return JSONResponse(
                        content=wrapped_body,
                        status_code=response.status_code,
                        headers=dict(response.headers),
                    )
                except Exception:
                    # In case of parsing errors or unsupported responses,
                    # return original.
                    return response

            return response

        return custom_route_handler
