"""Middleware enforcing API rate limiting constraints."""

from collections.abc import MutableMapping
from typing import Any

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import AppSettings
from app.shared.errors.builders import build_problem_details
from app.shared.interfaces.rate_limiter import (
    RateLimiter,
    RateLimitIdentityResolver,
    RateLimitKey,
    RateLimitPolicy,
)


class ClientIpRateLimitIdentityResolver(RateLimitIdentityResolver):
    """Resolves rate limit identity using the client's IP address from scope."""

    async def resolve_identity(self, scope: Scope) -> RateLimitKey:
        client = scope.get("client")
        ip = client[0] if client else "unknown"
        return RateLimitKey(value=ip)


class RateLimitingMiddleware:
    """Enforces rate limiting limits on incoming HTTP requests.

    Consumes an injected RateLimiter implementation, identifying clients by
    keys resolved via RateLimitIdentityResolver, and generating a structured
    RFC 9457 HTTP 429 Too Many Requests response if limits are exceeded.
    """

    def __init__(
        self,
        app: ASGIApp,
        rate_limiter: RateLimiter,
        settings: AppSettings,
        identity_resolver: RateLimitIdentityResolver | None = None,
    ) -> None:
        self.app = app
        self.rate_limiter = rate_limiter
        self.settings = settings
        self.identity_resolver = (
            identity_resolver or ClientIpRateLimitIdentityResolver()
        )
        self.policy = RateLimitPolicy(
            limit=settings.rate_limit_default_limit,
            period_seconds=settings.rate_limit_default_period,
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not self.settings.rate_limit_enabled:
            await self.app(scope, receive, send)
            return

        # Identify client key using identity resolver
        key = await self.identity_resolver.resolve_identity(scope)

        if await self.rate_limiter.is_rate_limited(key, self.policy):
            problem = build_problem_details(
                status=429,
                detail="Too many requests. Please try again later.",
                instance=scope.get("path", ""),
                title="too_many_requests",
            )
            response = JSONResponse(
                status_code=429,
                content=problem.model_dump(),
                media_type="application/problem+json",
            )
            async def dummy_receive() -> MutableMapping[str, Any]:
                return {}

            await response(scope, receive=dummy_receive, send=send)
            return

        await self.app(scope, receive, send)
