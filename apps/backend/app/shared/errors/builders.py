"""RFC 9457 Problem Details builders module."""

import http
from typing import Any

from app.shared.context.context import get_request_context
from app.shared.errors.problem_details import ProblemDetails


def build_problem_details(
    status: int,
    detail: str,
    instance: str,
    title: str | None = None,
    type_uri: str = "about:blank",
    errors: list[dict[str, Any]] | None = None,
    extensions: dict[str, Any] | None = None,
) -> ProblemDetails:
    """Builds an RFC 9457 ProblemDetails instance from context and input params."""
    ctx = get_request_context()

    # Try to extract correlation information from active RequestContext
    request_id = ctx.request_id if ctx else None
    correlation_id = ctx.correlation_id if ctx else None
    trace_id = ctx.trace_id if ctx else None

    # Resolve default title from status code if not provided
    if not title:
        try:
            title = http.HTTPStatus(status).phrase
        except ValueError:
            title = "HTTP Error"

    return ProblemDetails(
        type=type_uri,
        title=title,
        status=status,
        detail=detail,
        instance=instance,
        request_id=request_id,
        correlation_id=correlation_id,
        trace_id=trace_id,
        errors=errors,
        extensions=extensions,
    )
