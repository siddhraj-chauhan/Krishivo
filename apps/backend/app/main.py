"""Krishivo Backend application entry point."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.bootstrap.exceptions import register_exception_handlers
from app.bootstrap.lifecycle import ApplicationLifecycle
from app.bootstrap.middleware import register_middlewares
from app.bootstrap.routing import register_routes
from app.core.config import get_settings
from app.shared.security.rate_limiter import InMemoryRateLimiter

settings = get_settings()

# Default bootstrap implementation of the RateLimiter port
rate_limiter = InMemoryRateLimiter()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    """Manages application startup and shutdown lifecycle hooks."""
    await ApplicationLifecycle.startup(settings)
    try:
        yield
    finally:
        await ApplicationLifecycle.shutdown()


def create_app() -> FastAPI:
    """Orchestrates the construction and bootstrap configuration of the FastAPI app."""
    application = FastAPI(
        title="Krishivo Backend Service",
        lifespan=lifespan,
    )

    # 1. Register middleware onion (CORS, trusted hosts, request timing,
    # security headers, rate limiting, logging)
    register_middlewares(application, settings, rate_limiter)

    # 2. Register global exception handlers converting errors to RFC 9457
    # Problem Details
    register_exception_handlers(application)

    # 3. Register vertical slice routing and custom OpenAPI documentation schemas
    register_routes(application)

    return application


app = create_app()

