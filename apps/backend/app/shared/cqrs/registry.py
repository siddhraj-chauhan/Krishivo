"""CQRS Handler Registry abstraction."""

from typing import Any, Protocol


class HandlerRegistry(Protocol):
    """Abstract registry for CQRS command and query handlers.

    Decouples the CommandBus and QueryBus from the underlying
    Dependency Injection mechanism.
    """

    def register(self, request_type: type[Any], handler_type: type[Any]) -> None:
        """Registers a handler type for a specific request (command or query)."""
        ...

    def resolve(self, request_type: type[Any]) -> Any:
        """Resolves an instantiated handler for a specific request type."""
        ...
