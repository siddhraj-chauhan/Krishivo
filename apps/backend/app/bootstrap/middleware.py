"""Centralized middleware registration and execution onion ordering."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core.config import AppSettings
from app.shared.ids.generator import UuidCorrelationIdGenerator, UuidRequestIdGenerator
from app.shared.interfaces.rate_limiter import RateLimiter
from app.shared.middleware.context import RequestContextMiddleware
from app.shared.middleware.logging import RequestLoggingMiddleware
from app.shared.middleware.rate_limit import RateLimitingMiddleware
from app.shared.middleware.security import SecurityHeadersMiddleware
from app.shared.middleware.size_limit import RequestSizeLimitMiddleware


def register_middlewares(
    app: FastAPI,
    settings: AppSettings,
    rate_limiter: RateLimiter,
) -> None:
    """Configures the FastAPI middleware stack.

    ASGI executes middleware in the reverse order of registration
    (onion architecture). To preserve the following request flow:
      Incoming -> TrustedHost -> CORS -> SizeLimit -> Context ->
      Security -> GZip -> RateLimit -> Logging -> Route Endpoint
    We register them in the reverse order:
      1. RequestLoggingMiddleware (Innermost - closest to route)
      2. RateLimitingMiddleware
      3. GZipMiddleware
      4. SecurityHeadersMiddleware
      5. RequestContextMiddleware
      6. RequestSizeLimitMiddleware
      7. CORSMiddleware
      8. TrustedHostMiddleware (Outermost - executes first)
    """

    # 1. Innermost: Request Logging Middleware
    app.add_middleware(RequestLoggingMiddleware)

    # 2. Rate Limiting Middleware
    app.add_middleware(
        RateLimitingMiddleware,
        rate_limiter=rate_limiter,
        settings=settings,
    )

    # 3. GZip Compression Middleware
    if settings.gzip_enabled:
        app.add_middleware(
            GZipMiddleware,
            minimum_size=settings.gzip_min_size,
        )

    # 4. Security Response Headers Middleware
    app.add_middleware(
        SecurityHeadersMiddleware,
        settings=settings,
    )

    # 5. Request Context Middleware
    app.add_middleware(
        RequestContextMiddleware,
        request_id_generator=UuidRequestIdGenerator(),
        correlation_id_generator=UuidCorrelationIdGenerator(),
    )

    # 6. Request Size Limit Middleware (protect against payload overflow early)
    app.add_middleware(
        RequestSizeLimitMiddleware,
        max_content_length=settings.max_content_length,
    )

    # 7. CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
        max_age=settings.cors_max_age,
    )

    # 8. Outermost: Trusted Host Middleware
    if settings.trusted_hosts_enabled:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.trusted_hosts,
        )
