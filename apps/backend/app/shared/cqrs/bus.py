"""CQRS Bus implementations with Middleware support."""

import logging
from collections.abc import Awaitable, Callable
from typing import Any, Protocol, TypeVar

from app.shared.cqrs.abstractions import Command, Query

logger = logging.getLogger(__name__)

C = TypeVar("C", bound=Command[Any])
Q = TypeVar("Q", bound=Query[Any])
R = TypeVar("R")

# Middleware signatures
CommandMiddleware = Callable[
    [Command[Any], Callable[[], Awaitable[Any]]], Awaitable[Any]
]
QueryMiddleware = Callable[
    [Query[Any], Callable[[], Awaitable[Any]]], Awaitable[Any]
]


class HandlerRegistry(Protocol):
    """Abstract registry to resolve handlers."""
    def resolve(self, request_type: type[Any]) -> Any:
        ...


class CommandBus:
    """Dispatches commands to handlers through a middleware pipeline."""

    def __init__(self, registry: HandlerRegistry) -> None:
        self._middlewares: list[CommandMiddleware] = []
        self._registry = registry

    def use_middleware(self, middleware: CommandMiddleware) -> None:
        """Adds a middleware to the pipeline."""
        self._middlewares.append(middleware)

    async def execute(self, command: C) -> Any:
        """Executes a command through the middleware pipeline."""
        command_type = type(command)
        try:
            handler = self._registry.resolve(command_type)
        except Exception as e:
            msg = f"No handler registered for command: {command_type.__name__}"
            raise ValueError(msg) from e

        async def _execute_handler() -> Any:
            return await handler.handle(command)

        # Build pipeline from inside out
        pipeline: Callable[[], Awaitable[Any]] = _execute_handler
        for middleware in reversed(self._middlewares):
            def _build_step(
                mw: CommandMiddleware, nxt: Callable[[], Awaitable[Any]]
            ) -> Callable[[], Awaitable[Any]]:
                async def _step() -> Any:
                    return await mw(command, nxt)
                return _step

            pipeline = _build_step(middleware, pipeline)

        return await pipeline()


class QueryBus:
    """Dispatches queries to their registered handlers through a middleware pipeline."""

    def __init__(self, registry: HandlerRegistry) -> None:
        self._middlewares: list[QueryMiddleware] = []
        self._registry = registry

    def use_middleware(self, middleware: QueryMiddleware) -> None:
        """Adds a middleware to the pipeline."""
        self._middlewares.append(middleware)

    async def execute(self, query: Q) -> Any:
        """Executes a query through the middleware pipeline."""
        query_type = type(query)
        try:
            handler = self._registry.resolve(query_type)
        except Exception as e:
            msg = f"No handler registered for query: {query_type.__name__}"
            raise ValueError(msg) from e

        async def _execute_handler() -> Any:
            return await handler.handle(query)

        # Build pipeline from inside out
        pipeline: Callable[[], Awaitable[Any]] = _execute_handler
        for middleware in reversed(self._middlewares):
            def _build_step(
                mw: QueryMiddleware, nxt: Callable[[], Awaitable[Any]]
            ) -> Callable[[], Awaitable[Any]]:
                async def _step() -> Any:
                    return await mw(query, nxt)
                return _step

            pipeline = _build_step(middleware, pipeline)

        return await pipeline()
