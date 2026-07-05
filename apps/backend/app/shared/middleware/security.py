"""Middleware to enforce standard security headers on all HTTP responses."""

from collections.abc import MutableMapping
from typing import Any

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import AppSettings


class SecurityHeadersMiddleware:
    """Enforces premium security headers on outgoing HTTP responses.

    Configurable security options:
    - X-Content-Type-Options: nosniff
    - X-Frame-Options: DENY
    - Referrer-Policy
    - Permissions-Policy
    - Content-Security-Policy (CSP)
    - Strict-Transport-Security (HSTS) on HTTPS connections
    """

    def __init__(self, app: ASGIApp, settings: AppSettings) -> None:
        self.app = app
        self.settings = settings

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not self.settings.security_headers_enabled:
            await self.app(scope, receive, send)
            return

        # Determine if connection is HTTPS
        scheme = scope.get("scheme", "http")
        is_https = scheme == "https"
        if not is_https:
            for k, v in scope.get("headers", []):
                if k == b"x-forwarded-proto" and v == b"https":
                    is_https = True
                    break

        async def send_wrapper(message: MutableMapping[str, Any]) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)

                # Standard Security Headers
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"

                if self.settings.referrer_policy:
                    headers["Referrer-Policy"] = self.settings.referrer_policy

                if self.settings.permissions_policy:
                    headers["Permissions-Policy"] = self.settings.permissions_policy

                if self.settings.csp_directives:
                    headers["Content-Security-Policy"] = self.settings.csp_directives

                # Strict-Transport-Security (HSTS) - enforce when HTTPS is active
                if is_https and self.settings.hsts_max_age > 0:
                    headers["Strict-Transport-Security"] = (
                        f"max-age={self.settings.hsts_max_age}; "
                        "includeSubDomains; preload"
                    )

            await send(message)

        await self.app(scope, receive, send_wrapper)

