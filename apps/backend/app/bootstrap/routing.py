"""Routing and OpenAPI schema customization bootstrap module."""

from typing import Any

from fastapi import APIRouter, FastAPI
from fastapi.openapi.utils import get_openapi

from app.shared.http import X_CORRELATION_ID, X_REQUEST_ID, X_RESPONSE_TIME
from app.shared.routing.envelope import APIEnvelopeRoute
from app.shared.system.routes import router as system_router


def register_routes(app: FastAPI) -> None:
    """Registers application routes and configures OpenAPI schema documentation."""

    # 1. Mount root health endpoints (without envelope wrapper)
    app.include_router(system_router)

    # 2. Mount API v1 system health endpoints (without envelope wrapper)
    api_v1_system_router = APIRouter(prefix="/api/v1/system")
    api_v1_system_router.include_router(system_router)
    app.include_router(api_v1_system_router)

    # 3. Mount API v1 router with envelope response strategy
    api_v1_router = APIRouter(prefix="/api/v1", route_class=APIEnvelopeRoute)

    @api_v1_router.get("/test-envelope")
    async def test_envelope() -> dict[str, str]:
        """Simple testing route to verify success envelope response strategy."""
        return {"message": "Success!"}

    app.include_router(api_v1_router)

    # 4. Set custom OpenAPI generator to document Request and Response headers
    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema

        openapi_schema = get_openapi(
            title="Krishivo Backend API",
            version="1.0.0",
            description=(
                "Production-ready core API Platform for Krishivo Backend Services."
            ),
            routes=app.routes,
            contact={
                "name": "Krishivo Platform Team",
                "email": "platform-team@krishivo.com",
            },
            license_info={
                "name": "MIT License",
                "url": "https://opensource.org/licenses/MIT",
            },
        )

        # Reusable OpenAPI examples definitions
        success_envelope_example = {
            "success": True,
            "data": {
                "message": "Operation completed successfully."
            },
            "meta": {
                "apiVersion": "v1",
                "schemaVersion": "1.0.0",
                "timestamp": "2026-07-05T12:00:00.000000Z",
                "requestId": "req-12345",
                "correlationId": "corr-67890",
                "traceId": "trace-abcde12345",
                "executionTime": "0.0450s"
            }
        }

        validation_error_example = {
            "type": "about:blank",
            "title": "Unprocessable Entity",
            "status": 422,
            "detail": "Request input validation failed.",
            "instance": "/api/v1/resource",
            "request_id": "req-12345",
            "correlation_id": "corr-67890",
            "trace_id": "trace-abcde12345",
            "errors": [
                {
                    "loc": ["body", "email"],
                    "msg": "value is not a valid email address",
                    "type": "value_error.email"
                }
            ],
            "extensions": None
        }

        rate_limit_error_example = {
            "type": "about:blank",
            "title": "too_many_requests",
            "status": 429,
            "detail": "Too many requests. Please try again later.",
            "instance": "/api/v1/resource",
            "request_id": "req-12345",
            "correlation_id": "corr-67890",
            "trace_id": "trace-abcde12345",
            "extensions": None
        }

        internal_server_error_example = {
            "type": "about:blank",
            "title": "internal_server_error",
            "status": 500,
            "detail": "An unexpected error occurred. Please contact support.",
            "instance": "/api/v1/resource",
            "request_id": "req-12345",
            "correlation_id": "corr-67890",
            "trace_id": "trace-abcde12345",
            "extensions": None
        }

        generic_error_example = {
            "type": "about:blank",
            "title": "Bad Request",
            "status": 400,
            "detail": "Detailed explanation of the occurred client error.",
            "instance": "/api/v1/resource",
            "request_id": "req-12345",
            "correlation_id": "corr-67890",
            "trace_id": "trace-abcde12345",
            "extensions": None
        }

        # Register reusable examples in global components
        components = openapi_schema.setdefault("components", {})
        examples = components.setdefault("examples", {})
        examples["SuccessEnvelope"] = {"value": success_envelope_example}
        examples["ValidationErrorProblem"] = {"value": validation_error_example}
        examples["RateLimitErrorProblem"] = {"value": rate_limit_error_example}
        examples["InternalServerErrorProblem"] = {
            "value": internal_server_error_example
        }
        examples["GenericErrorProblem"] = {"value": generic_error_example}

        # Inject Request/Response correlation headers into OpenAPI specs
        for path, path_item in openapi_schema.get("paths", {}).items():
            if not path.startswith("/api/"):
                continue

            for _method, operation in path_item.items():
                parameters = operation.get("parameters", [])

                # Document Request headers
                parameters.append({
                    "name": X_REQUEST_ID,
                    "in": "header",
                    "required": False,
                    "schema": {"type": "string"},
                    "description": "Client or gateway generated Request ID.",
                })
                parameters.append({
                    "name": X_CORRELATION_ID,
                    "in": "header",
                    "required": False,
                    "schema": {"type": "string"},
                    "description": (
                        "Correlation ID for distributed service tracing."
                    ),
                })
                operation["parameters"] = parameters

                # Document Response headers
                responses = operation.get("responses", {})
                for status_code, response in responses.items():
                    headers = response.get("headers", {})
                    headers[X_REQUEST_ID] = {
                        "schema": {"type": "string"},
                        "description": (
                            "Processed request correlation identifier."
                        ),
                    }
                    headers[X_CORRELATION_ID] = {
                        "schema": {"type": "string"},
                        "description": (
                            "Distributed transaction correlation identifier."
                        ),
                    }
                    headers[X_RESPONSE_TIME] = {
                        "schema": {"type": "string"},
                        "description": "Server processing latency.",
                    }
                    response["headers"] = headers

                    # Swap application/json with application/problem+json
                    # for status codes >= 400
                    try:
                        is_error = int(status_code) >= 400
                    except ValueError:
                        is_error = status_code.lower() in ("default", "4xx", "5xx")

                    if is_error and "content" in response:
                        content = response["content"]
                        if "application/json" in content:
                            content["application/problem+json"] = (
                                content.pop("application/json")
                            )

                        if "application/problem+json" in content:
                            example_map = {
                                "422": validation_error_example,
                                "429": rate_limit_error_example,
                                "500": internal_server_error_example,
                            }
                            ex = example_map.get(
                                status_code, generic_error_example
                            )
                            content["application/problem+json"]["example"] = ex
                    elif not is_error and "content" in response:
                        content = response["content"]
                        if "application/json" in content:
                            content["application/json"]["example"] = (
                                success_envelope_example
                            )

        app.openapi_schema = openapi_schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore[method-assign]
