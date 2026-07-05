"""Middleware protecting the system from excessively large request bodies."""

import contextlib
from collections.abc import MutableMapping
from typing import Any

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.shared.errors.builders import build_problem_details
from app.shared.errors.exceptions import AppException


class RequestSizeLimitMiddleware:
    """Enforces request payload size limits.

    Rejects requests exceeding the maximum allowed size (max_content_length)
    early via Content-Length or during chunked streaming transfers.
    """

    def __init__(self, app: ASGIApp, max_content_length: int) -> None:
        self.app = app
        self.max_content_length = max_content_length

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # 1. Inspect Content-Length header for early rejection
        content_length = 0
        has_content_length = False
        for k, v in scope.get("headers", []):
            if k == b"content-length":
                has_content_length = True
                with contextlib.suppress(ValueError):
                    content_length = int(v)
                break

        if has_content_length and content_length > self.max_content_length:
            await self._send_413(scope, send)
            return

        # 2. Wrap receive channel to protect against chunked/streamed transfers
        total_read = 0
        sent_413 = False

        async def wrapped_receive() -> MutableMapping[str, Any]:
            nonlocal total_read, sent_413
            if sent_413:
                return {"type": "http.disconnect"}

            message = await receive()
            if message["type"] == "http.request":
                body = message.get("body", b"")
                total_read += len(body)
                if total_read > self.max_content_length:
                    sent_413 = True
                    await self._send_413(scope, send)
                    return {"type": "http.disconnect"}
            return message

        async def wrapped_send(message: MutableMapping[str, Any]) -> None:
            if sent_413:
                return
            await send(message)

        try:
            await self.app(scope, wrapped_receive, wrapped_send)
        except AppException as e:
            if e.status_code == 413:
                # If not caught inside routing, send response directly
                await self._send_413(scope, send)
            else:
                raise e

    async def _send_413(self, scope: Scope, send: Send) -> None:
        """Sends a structured 413 Payload Too Large RFC 9457 response."""
        problem = build_problem_details(
            status=413,
            detail=(
                "Request payload exceeds the limit of "
                f"{self.max_content_length} bytes."
            ),
            instance=scope.get("path", ""),
            title="payload_too_large",
        )
        response = JSONResponse(
            status_code=413,
            content=problem.model_dump(),
            media_type="application/problem+json",
        )
        async def dummy_receive() -> MutableMapping[str, Any]:
            return {}

        # Call response as an ASGI app
        await response(scope, receive=dummy_receive, send=send)

