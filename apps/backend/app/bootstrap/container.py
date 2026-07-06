"""Lightweight Dependency Injection Container for CQRS Handlers and Services."""

import inspect
from collections.abc import Callable
from typing import Any, TypeVar

from app.shared.cqrs.behaviors import logging_behavior
from app.shared.cqrs.bus import CommandBus, QueryBus

T = TypeVar("T")


class DependencyContainer:
    """A lightweight IoC container for resolving module dependencies."""

    def __init__(self) -> None:
        self._factories: dict[type[Any], Callable[[], Any]] = {}
        self._instances: dict[type[Any], Any] = {}

    def register_singleton(self, interface: type[T], instance: T) -> None:
        """Register a pre-instantiated singleton."""
        self._instances[interface] = instance

    def register_factory(self, interface: type[T], factory: Callable[[], T]) -> None:
        """Register a factory function for transient resolution."""
        self._factories[interface] = factory

    def register_type(self, concrete_type: type[T]) -> None:
        """Registers a concrete type to be resolved via constructor injection."""
        self._factories[concrete_type] = lambda: self._build(concrete_type)

    def resolve(self, interface: type[T]) -> T:
        """Resolve a dependency from the container."""
        from typing import cast

        # 1. Check singletons
        if interface in self._instances:
            return cast(T, self._instances[interface])

        # 2. Check factories
        if interface in self._factories:
            return cast(T, self._factories[interface]())

        # 3. Attempt auto-wiring if it's a concrete class
        if inspect.isclass(interface):
            return self._build(interface)

        raise ValueError(f"Could not resolve dependency for {interface}")

    def _build(self, cls: type[T]) -> T:
        """Attempts to auto-wire the constructor of a class."""
        sig = inspect.signature(cls.__init__)
        params = {}
        for name, param in sig.parameters.items():
            if name == "self":
                continue
            if param.annotation == inspect.Parameter.empty:
                raise ValueError(
                    f"Cannot auto-wire {cls.__name__}: missing type hint for {name}"
                )

            # Recursively resolve dependencies
            params[name] = self.resolve(param.annotation)

        return cls(**params)

# Global composition root
global_container = DependencyContainer()

class ContainerHandlerRegistry:
    """An implementation of HandlerRegistry that uses the DependencyContainer."""
    def __init__(self, container: DependencyContainer) -> None:
        self._container = container
        self._registry: dict[type[Any], type[Any]] = {}

    def register(self, request_type: type[Any], handler_type: type[Any]) -> None:
        """Registers a handler type and maps it in the container."""
        self._registry[request_type] = handler_type
        # Also ensure the container knows how to build the handler
        self._container.register_type(handler_type)

    def resolve(self, request_type: type[Any]) -> Any:
        """Resolves the instantiated handler for the given request type."""
        if request_type not in self._registry:
            msg = f"No handler registered for request type: {request_type.__name__}"
            raise ValueError(msg)

        handler_type = self._registry[request_type]
        return self._container.resolve(handler_type)


global_handler_registry = ContainerHandlerRegistry(global_container)

# Provide the buses mapped to the new global registry
_command_bus = CommandBus(global_handler_registry)
_command_bus.use_middleware(logging_behavior)

_query_bus = QueryBus(global_handler_registry)
_query_bus.use_middleware(logging_behavior)

global_container.register_singleton(CommandBus, _command_bus)
global_container.register_singleton(QueryBus, _query_bus)
