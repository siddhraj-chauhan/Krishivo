"""Standard exception handlers for FastAPI/Starlette."""

import contextlib
import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError as PydanticValidationError
from starlette.exceptions import HTTPException

from app.shared.context.context import get_request_context
from app.shared.errors.builders import build_problem_details
from app.shared.errors.exceptions import AppException
from app.shared.utils.redact import redact_sensitive_data

logger = logging.getLogger(__name__)


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handles custom AppExceptions by generating standard ProblemDetails."""
    extensions = None
    if exc.details:
        extensions = {
            k: v for k, v in exc.details.items() if k != "errors"
        }
    problem = build_problem_details(
        status=exc.status_code,
        detail=exc.message,
        instance=request.url.path,
        title=exc.code,
        errors=exc.details.get("errors") if exc.details else None,
        extensions=extensions or None,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=problem.model_dump(),
        media_type="application/problem+json",
    )


async def request_validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handles FastAPI input validation errors."""
    errors = []
    for error in exc.errors():
        errors.append({
            "loc": [str(loc) for loc in error["loc"]],
            "msg": error["msg"],
            "type": error["type"],
        })

    problem = build_problem_details(
        status=422,
        detail="Request input validation failed.",
        instance=request.url.path,
        title="validation_error",
        errors=errors,
    )
    return JSONResponse(
        status_code=422,
        content=problem.model_dump(),
        media_type="application/problem+json",
    )


async def pydantic_validation_exception_handler(
    request: Request, exc: PydanticValidationError
) -> JSONResponse:
    """Handles Pydantic internal model validation errors."""
    errors = []
    for error in exc.errors():
        errors.append({
            "loc": [str(loc) for loc in error["loc"]],
            "msg": error["msg"],
            "type": error["type"],
        })

    problem = build_problem_details(
        status=422,
        detail="Internal model validation failed.",
        instance=request.url.path,
        title="validation_error",
        errors=errors,
    )
    return JSONResponse(
        status_code=422,
        content=problem.model_dump(),
        media_type="application/problem+json",
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handles standard Starlette/FastAPI HTTPExceptions."""
    problem = build_problem_details(
        status=exc.status_code,
        detail=str(exc.detail),
        instance=request.url.path,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=problem.model_dump(),
        media_type="application/problem+json",
    )


async def unexpected_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Handles any uncaught unexpected standard python Exception."""
    ctx = get_request_context()

    # Redact sensitive client headers
    headers_dict = dict(request.headers)
    redacted_headers = redact_sensitive_data(headers_dict)

    # Extract query parameters safely
    query_params = dict(request.query_params)
    redacted_query = redact_sensitive_data(query_params)

    # Calculate execution time
    execution_time_seconds = ctx.elapsed_seconds if ctx else 0.0
    execution_time_ms = ctx.elapsed_ms if ctx else 0.0

    # Calculate request size when available
    request_size = None
    content_length = request.headers.get("content-length")
    if content_length:
        with contextlib.suppress(ValueError):
            request_size = int(content_length)

    problem = build_problem_details(
        status=500,
        detail="An unexpected error occurred. Please contact support.",
        instance=request.url.path,
        title="internal_server_error",
    )
    response = JSONResponse(
        status_code=500,
        content=problem.model_dump(),
        media_type="application/problem+json",
    )

    # Calculate response size
    response_size = len(response.body)

    # Enrich log context with full request metadata
    request_info = {
        "method": request.method,
        "path": request.url.path,
        "query_params": redacted_query,
        "client_ip": request.client.host if request.client else "unknown",
        "user_agent": request.headers.get("user-agent"),
        "headers": redacted_headers,
        "request_id": ctx.request_id if ctx else "unknown",
        "correlation_id": ctx.correlation_id if ctx else "unknown",
        "trace_id": ctx.trace_id if ctx else "unknown",
        "execution_time_seconds": execution_time_seconds,
        "execution_time_ms": execution_time_ms,
        "request_size": request_size,
        "response_size": response_size,
    }

    logger.exception(
        f"An unexpected server error occurred: {exc}",
        extra={"request_info": request_info}
    )

    return response
