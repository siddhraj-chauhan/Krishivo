"""CQRS Handler interfaces."""

from typing import Any, Protocol, TypeVar

from app.shared.cqrs.abstractions import Command, Query

C = TypeVar("C", bound=Command[Any], contravariant=True)
R = TypeVar("R", covariant=True)
Q = TypeVar("Q", bound=Query[Any], contravariant=True)


class CommandHandler(Protocol[C, R]):
    """Protocol for all command handlers."""

    async def handle(self, command: C) -> R:
        """Executes the command and returns a result."""
        ...


class QueryHandler(Protocol[Q, R]):
    """Protocol for all query handlers."""

    async def handle(self, query: Q) -> R:
        """Executes the query and returns a result."""
        ...
