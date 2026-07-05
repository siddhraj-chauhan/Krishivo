from fastapi import Request

from app.shared.context.context import RequestContext, get_request_context


async def get_current_request_context(_request: Request) -> RequestContext:
    """FastAPI dependency to retrieve the active RequestContext.

    Raises:
        RuntimeError: If RequestContext is not active in the current execution scope.
    """
    ctx = get_request_context()
    if ctx is None:
        raise RuntimeError("No active RequestContext found in current context.")
    return ctx
