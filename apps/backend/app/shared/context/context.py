import dataclasses
from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CorrelationContext:
    """Contains telemetry identifiers for request correlation and tracing."""
    request_id: str
    correlation_id: str
    trace_id: str | None = None
    span_id: str | None = None


@dataclass(frozen=True, slots=True)
class RequestContext:
    """Carries contextual metadata about the current execution flow.

    Composes CorrelationContext for request tracking and logs propagation.
    """
    correlation: CorrelationContext
    user_id: str | None = None
    tenant_id: str | None = None
    language: str | None = None
    timezone: str | None = None
    device_id: str | None = None
    session_id: str | None = None
    client_ip: str | None = None
    user_agent: str | None = None

    @classmethod
    def create(
        cls,
        correlation: CorrelationContext | None = None,
        user_id: str | None = None,
        tenant_id: str | None = None,
        language: str | None = None,
        timezone: str | None = None,
        device_id: str | None = None,
        session_id: str | None = None,
        client_ip: str | None = None,
        user_agent: str | None = None,
        # Backward-compatible fields
        request_id: str | None = None,
        correlation_id: str | None = None,
        trace_id: str | None = None,
        span_id: str | None = None,
    ) -> "RequestContext":
        """Factory method to construct a RequestContext while keeping backward
        compatibility.
        """
        if correlation is None:
            if request_id is None or correlation_id is None:
                raise ValueError(
                    "Either 'correlation' object or 'request_id' and "
                    "'correlation_id' must be provided."
                )
            correlation = CorrelationContext(
                request_id=request_id,
                correlation_id=correlation_id,
                trace_id=trace_id,
                span_id=span_id,
            )
        return cls(
            correlation=correlation,
            user_id=user_id,
            tenant_id=tenant_id,
            language=language,
            timezone=timezone,
            device_id=device_id,
            session_id=session_id,
            client_ip=client_ip,
            user_agent=user_agent,
        )

    @classmethod
    def empty(cls) -> "RequestContext":
        """Create an empty or dummy RequestContext for non-request execution scopes."""
        correlation = CorrelationContext(
            request_id="empty",
            correlation_id="empty",
        )
        return cls(correlation=correlation)

    @property
    def request_id(self) -> str:
        """Alias forwarder to preserve backward compatibility."""
        return self.correlation.request_id

    @property
    def correlation_id(self) -> str:
        """Alias forwarder to preserve backward compatibility."""
        return self.correlation.correlation_id

    @property
    def trace_id(self) -> str | None:
        """Alias forwarder to preserve backward compatibility."""
        return self.correlation.trace_id

    @property
    def span_id(self) -> str | None:
        """Alias forwarder to preserve backward compatibility."""
        return self.correlation.span_id


_request_context_var: ContextVar[RequestContext | None] = ContextVar(
    "request_context",
    default=None
)


class RequestContextManager:
    """Manages the propagation and lifecycle of RequestContext."""

    @staticmethod
    def get() -> RequestContext | None:
        """Retrieve the current RequestContext from contextvars, or None if not set."""
        return _request_context_var.get()

    @staticmethod
    def set(context: RequestContext) -> Token[RequestContext | None]:
        """Bind the RequestContext to the current execution thread/task."""
        return _request_context_var.set(context)

    @staticmethod
    def reset(token: Token[RequestContext | None]) -> None:
        """Reset the RequestContext back to the state before set was called."""
        _request_context_var.reset(token)

    @staticmethod
    def clear() -> None:
        """Clear the current RequestContext."""
        _request_context_var.set(None)

    @staticmethod
    def clone() -> RequestContext | None:
        """Clone the current RequestContext if it exists."""
        current = _request_context_var.get()
        if current is None:
            return None
        return dataclasses.replace(current)

    @staticmethod
    @contextmanager
    def scope(context: RequestContext) -> Generator[None]:
        """Context manager to scope the lifespan of a RequestContext."""
        token = _request_context_var.set(context)
        try:
            yield
        finally:
            _request_context_var.reset(token)


# Backward-compatible functional hooks
def get_request_context() -> RequestContext | None:
    """Retrieve the current RequestContext from contextvars, or None if not set."""
    return RequestContextManager.get()


@contextmanager
def request_context_scope(context: RequestContext) -> Generator[None]:
    """Context manager to scope the lifespan of a RequestContext."""
    with RequestContextManager.scope(context):
        yield
