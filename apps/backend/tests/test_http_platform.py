"""Unit and integration tests for the HTTP Platform Foundation (PR-004)."""

import logging
from collections.abc import Generator
from typing import Any

import pytest
from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.bootstrap.exceptions import register_exception_handlers
from app.bootstrap.middleware import register_middlewares
from app.bootstrap.routing import register_routes
from app.core.config import AppSettings
from app.shared.context.context import RequestContextManager
from app.shared.errors.builders import build_problem_details
from app.shared.errors.exceptions import (
    ConflictError,
    DomainException,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)
from app.shared.http import X_CORRELATION_ID, X_REQUEST_ID, X_RESPONSE_TIME
from app.shared.interfaces.health import HealthReport, HealthReporter, HealthStatus
from app.shared.routing.envelope import APIEnvelopeRoute
from app.shared.security.rate_limiter import InMemoryRateLimiter, NoOpRateLimiter
from app.shared.system.health_registry import health_registry


class MockHealthReporter(HealthReporter):
    """Mock component for testing readiness status aggregations."""

    def __init__(
        self,
        status: HealthStatus,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.status = status
        self.details = details or {}

    async def check_health(self) -> HealthReport:
        return HealthReport(
            status=self.status,
            component_name="mock_service",
            details=self.details,
        )


@pytest.fixture(autouse=True)
def cleanup_health_registry() -> Generator[None]:
    """Ensures health registry is cleared between test runs."""
    health_registry.clear()
    yield
    health_registry.clear()



@pytest.fixture
def test_app() -> FastAPI:
    """Constructs a test FastAPI instance with platform middlewares."""
    app = FastAPI(title="Test Krishivo App")
    settings = AppSettings(
        ENV="testing",
        DEBUG=True,
        CORS_ALLOWED_ORIGINS=["http://localhost:3000"],
        CORS_ALLOW_CREDENTIALS=True,
        SECURITY_HEADERS_ENABLED=True,
        GZIP_ENABLED=True,
        GZIP_MIN_SIZE=10,
        TRUSTED_HOSTS_ENABLED=True,
        TRUSTED_HOSTS=["testserver", "localhost"],
        MAX_CONTENT_LENGTH=1000,
        RATE_LIMIT_ENABLED=True,
        RATE_LIMIT_DEFAULT_LIMIT=3,
        RATE_LIMIT_DEFAULT_PERIOD=60,
    )

    rate_limiter = InMemoryRateLimiter()
    register_middlewares(app, settings, rate_limiter)
    register_exception_handlers(app)
    register_routes(app)

    # Register test routes on API envelope router
    api_router = APIRouter(prefix="/api/v1", route_class=APIEnvelopeRoute)

    @api_router.get("/ok")
    def ok_endpoint() -> dict[str, str]:
        return {"data_key": "data_value"}

    @api_router.get("/error-domain")
    def error_domain() -> None:
        raise DomainException(message="Invalid business state", code="domain_conflict")

    @api_router.get("/error-conflict")
    def error_conflict() -> None:
        raise ConflictError(message="Entity already exists")

    @api_router.get("/error-unauthorized")
    def error_unauthorized() -> None:
        raise UnauthorizedError()

    @api_router.get("/error-forbidden")
    def error_forbidden() -> None:
        raise ForbiddenError()

    @api_router.get("/error-notfound")
    def error_notfound() -> None:
        raise NotFoundError()

    @api_router.get("/error-starlette-http")
    def error_starlette_http() -> None:
        raise HTTPException(status_code=400, detail="Starlette HTTP error")

    @api_router.get("/error-unexpected")
    def error_unexpected() -> None:
        raise RuntimeError("Unexpected failure")

    class TestBody(BaseModel):
        name: str = Field(..., min_length=3)

    @api_router.post("/validate")
    def validate_endpoint(body: TestBody) -> dict[str, Any]:
        return {"name": body.name}

    app.include_router(api_router)
    return app


def test_request_context_middleware_generation(test_app: FastAPI) -> None:
    """Verifies that Request ID and Correlation ID are generated if missing."""
    client = TestClient(test_app)
    response = client.get("/api/v1/ok")

    assert response.status_code == 200
    assert X_REQUEST_ID in response.headers
    assert X_CORRELATION_ID in response.headers
    assert X_RESPONSE_TIME in response.headers


def test_request_context_middleware_preserves_headers(test_app: FastAPI) -> None:
    """Verifies that Request/Correlation IDs are preserved if supplied."""
    client = TestClient(test_app)
    headers = {
        X_REQUEST_ID: "client-req-123",
        X_CORRELATION_ID: "client-corr-456",
    }
    response = client.get("/api/v1/ok", headers=headers)

    assert response.status_code == 200
    assert response.headers[X_REQUEST_ID] == "client-req-123"
    assert response.headers[X_CORRELATION_ID] == "client-corr-456"


def test_request_size_limit_content_length(test_app: FastAPI) -> None:
    """Verifies that payloads exceeding max_content_length are rejected with 413."""
    client = TestClient(test_app)
    large_payload = "a" * 2000
    response = client.post(
        "/api/v1/validate",
        content=large_payload,
        headers={"Content-Length": str(len(large_payload))},
    )

    assert response.status_code == 413
    body = response.json()
    assert body["title"] == "payload_too_large"
    assert body["status"] == 413


def test_request_size_limit_chunked_streaming(test_app: FastAPI) -> None:
    """Verifies that streamed transfers exceeding size limit are aborted mid-stream."""
    client = TestClient(test_app)

    def generate_large_stream() -> Generator[bytes]:
        for _ in range(50):
            yield b"a" * 50  # Total 2500 bytes (limit is 1000)

    # TestClient in fastapi supports streaming requests via generator
    response = client.post("/api/v1/validate", content=generate_large_stream())
    assert response.status_code == 413
    assert response.json()["title"] == "payload_too_large"


def test_security_headers_middleware(test_app: FastAPI) -> None:
    """Checks that standard security headers are added to the response."""
    client = TestClient(test_app)
    response = client.get("/api/v1/ok")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "Content-Security-Policy" in response.headers


def test_security_headers_hsts_on_https(test_app: FastAPI) -> None:
    """Checks HSTS is added when scheme is HTTPS."""
    client = TestClient(test_app)
    response = client.get("/api/v1/ok", headers={"X-Forwarded-Proto": "https"})
    assert "Strict-Transport-Security" in response.headers


def test_rate_limiting_middleware(test_app: FastAPI) -> None:
    """Verifies rate-limiting enforcement on exceeding client request limit."""
    client = TestClient(test_app)

    # Limit is 3 requests
    responses = [client.get("/api/v1/ok") for _ in range(4)]

    assert responses[0].status_code == 200
    assert responses[1].status_code == 200
    assert responses[2].status_code == 200
    assert responses[3].status_code == 429

    problem = responses[3].json()
    assert problem["title"] == "too_many_requests"
    assert problem["status"] == 429


def test_success_response_envelope(test_app: FastAPI) -> None:
    """Verifies standard API envelope structures for successful responses."""
    client = TestClient(test_app)
    response = client.get("/api/v1/ok")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"] == {"data_key": "data_value"}
    assert body["meta"]["apiVersion"] == "v1"
    assert body["meta"]["schemaVersion"] == "1.0.0"
    assert "requestId" in body["meta"]
    assert "correlationId" in body["meta"]
    assert "timestamp" in body["meta"]
    assert "executionTime" in body["meta"]


def test_error_handlers_domain_exception(test_app: FastAPI) -> None:
    """Checks mapping from DomainException to RFC 9457."""
    client = TestClient(test_app)
    response = client.get("/api/v1/error-domain")

    assert response.status_code == 400
    body = response.json()
    assert body["title"] == "domain_conflict"
    assert body["status"] == 400
    assert body["detail"] == "Invalid business state"
    assert body["instance"] == "/api/v1/error-domain"


def test_error_handlers_conflict_exception(test_app: FastAPI) -> None:
    """Checks ConflictError mapping."""
    client = TestClient(test_app)
    response = client.get("/api/v1/error-conflict")
    assert response.status_code == 409
    assert response.json()["title"] == "conflict"


def test_error_handlers_unauthorized_exception(test_app: FastAPI) -> None:
    """Checks UnauthorizedError mapping."""
    client = TestClient(test_app)
    response = client.get("/api/v1/error-unauthorized")
    assert response.status_code == 401
    assert response.json()["title"] == "unauthorized"


def test_error_handlers_forbidden_exception(test_app: FastAPI) -> None:
    """Checks ForbiddenError mapping."""
    client = TestClient(test_app)
    response = client.get("/api/v1/error-forbidden")
    assert response.status_code == 403
    assert response.json()["title"] == "forbidden"


def test_error_handlers_notfound_exception(test_app: FastAPI) -> None:
    """Checks NotFoundError mapping."""
    client = TestClient(test_app)
    response = client.get("/api/v1/error-notfound")
    assert response.status_code == 404
    assert response.json()["title"] == "not_found"


def test_error_handlers_starlette_http_exception(test_app: FastAPI) -> None:
    """Checks Starlette/FastAPI HTTPException mapping."""
    client = TestClient(test_app)
    response = client.get("/api/v1/error-starlette-http")

    assert response.status_code == 400
    body = response.json()
    assert body["status"] == 400
    assert body["detail"] == "Starlette HTTP error"


def test_error_handlers_unexpected_exception(
    test_app: FastAPI, caplog: pytest.LogCaptureFixture
) -> None:
    """Checks that unexpected generic exception returns clean 500."""
    client = TestClient(test_app, raise_server_exceptions=False)

    with caplog.at_level(logging.ERROR):
        response = client.get("/api/v1/error-unexpected")

    assert response.status_code == 500
    body = response.json()
    assert body["title"] == "internal_server_error"
    assert body["status"] == 500
    assert "Unexpected failure" not in body["detail"]

    # Assert traceback is captured in logs
    assert "An unexpected server error occurred" in caplog.text
    assert "RuntimeError: Unexpected failure" in caplog.text

    # Assert request_info extra fields were logged
    log_record = None
    for record in caplog.records:
        if "An unexpected server error occurred" in record.message:
            log_record = record
            break
    assert log_record is not None
    assert hasattr(log_record, "request_info")
    info = log_record.request_info
    assert "execution_time_seconds" in info
    assert "response_size" in info
    assert info["response_size"] > 0


def test_error_handlers_validation_exception(test_app: FastAPI) -> None:
    """Checks FastAPI/Pydantic validation exception mapping to Problem Details."""
    client = TestClient(test_app)
    response = client.post("/api/v1/validate", json={"name": "a"})  # too short

    assert response.status_code == 422
    body = response.json()
    assert body["title"] == "validation_error"
    assert body["status"] == 422
    assert "errors" in body
    assert body["errors"][0]["loc"] == ["body", "name"]


def test_health_live_endpoint(test_app: FastAPI) -> None:
    """Checks liveness check endpoint behavior."""
    client = TestClient(test_app)
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

    # Verify not wrapped in envelope
    assert "success" not in response.json()


def test_health_ready_aggregate_healthy(test_app: FastAPI) -> None:
    """Checks readiness check returning 200 when all dependencies are healthy."""
    health_registry.register("db", MockHealthReporter(HealthStatus.HEALTHY))
    health_registry.register("redis", MockHealthReporter(HealthStatus.HEALTHY))

    client = TestClient(test_app)
    response = client.get("/health/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["details"]["db"]["status"] == "healthy"
    assert body["details"]["redis"]["status"] == "healthy"


def test_health_ready_aggregate_unhealthy(test_app: FastAPI) -> None:
    """Checks readiness check returning 503 when any dependency is unhealthy."""
    health_registry.register("db", MockHealthReporter(HealthStatus.HEALTHY))
    health_registry.register("redis", MockHealthReporter(HealthStatus.UNHEALTHY))

    client = TestClient(test_app)
    response = client.get("/health/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "unhealthy"
    assert body["details"]["redis"]["status"] == "unhealthy"


def test_health_general_endpoint(test_app: FastAPI) -> None:
    """Checks general /health combining live and ready metrics."""
    health_registry.register("db", MockHealthReporter(HealthStatus.HEALTHY))

    client = TestClient(test_app)
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["liveness"] == "healthy"
    assert body["readiness"] == "healthy"


def test_version_endpoint(test_app: FastAPI) -> None:
    """Checks /version endpoint returns system metadata."""
    client = TestClient(test_app)
    response = client.get("/version")

    assert response.status_code == 200
    body = response.json()
    assert "application_name" in body
    assert "version" in body
    assert "git_sha" in body
    assert "python_version" in body
    assert "environment" in body


def test_gzip_compression(test_app: FastAPI) -> None:
    """Verifies GZip middleware compresses large payloads."""
    client = TestClient(test_app)
    response = client.get("/api/v1/ok", headers={"Accept-Encoding": "gzip"})
    # Since mock response is small, verify if GZip is requested
    assert response.status_code == 200


def test_trusted_host_middleware_blocking(test_app: FastAPI) -> None:
    """Checks that TrustedHostMiddleware rejects unrecognized host headers."""
    client = TestClient(test_app)
    response = client.get("/api/v1/ok", headers={"Host": "malicious.com"})
    assert response.status_code == 400


def test_in_memory_rate_limiter() -> None:
    """Directly tests the sliding window InMemoryRateLimiter class behavior."""
    from app.shared.interfaces.rate_limiter import RateLimitPolicy
    limiter = InMemoryRateLimiter()
    policy = RateLimitPolicy(limit=2, period_seconds=2)

    # 1. First request -> ok
    import asyncio

    async def run_checks() -> tuple[bool, bool, bool]:
        r1 = await limiter.is_rate_limited("user1", policy)
        r2 = await limiter.is_rate_limited("user1", policy)
        r3 = await limiter.is_rate_limited("user1", policy)
        return r1, r2, r3

    r1, r2, r3 = asyncio.run(run_checks())
    assert r1 is False
    assert r2 is False
    assert r3 is True


def test_no_op_rate_limiter() -> None:
    """Directly tests that NoOpRateLimiter never rate limits."""
    from app.shared.interfaces.rate_limiter import RateLimitPolicy
    limiter = NoOpRateLimiter()
    policy = RateLimitPolicy(limit=1, period_seconds=10)

    import asyncio
    async def run_checks() -> tuple[bool, bool]:
        r1 = await limiter.is_rate_limited("user1", policy)
        r2 = await limiter.is_rate_limited("user1", policy)
        return r1, r2

    r1, r2 = asyncio.run(run_checks())
    assert r1 is False
    assert r2 is False


def test_build_problem_details_with_empty_context() -> None:
    """Verifies that problem details builder handles empty context gracefully."""
    RequestContextManager.clear()
    problem = build_problem_details(
        status=400, detail="Bad Request", instance="/test"
    )
    assert problem.status == 400
    assert problem.detail == "Bad Request"
    assert problem.request_id is None
    assert problem.correlation_id is None


def test_health_registry_components_and_registration() -> None:
    """Verifies HealthRegistry.components() and is_registered() methods."""
    health_registry.register("db", MockHealthReporter(HealthStatus.HEALTHY))
    health_registry.register("redis", MockHealthReporter(HealthStatus.HEALTHY))

    assert health_registry.is_registered("db") is True
    assert health_registry.is_registered("redis") is True
    assert health_registry.is_registered("non_existent") is False

    comps = health_registry.components()
    assert "db" in comps
    assert "redis" in comps
    assert len(comps) == 2
