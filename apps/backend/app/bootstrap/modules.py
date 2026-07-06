"""Module self-registration abstractions for the bootstrap layer."""

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Protocol

from fastapi import FastAPI

logger = logging.getLogger(__name__)


@dataclass
class ModuleMetadata:
    """Metadata describing a business module."""
    name: str
    description: str
    version: str = "1.0.0"


class ModuleDefinition(Protocol):
    """Protocol that every Krishivo feature module must implement."""

    @property
    def metadata(self) -> ModuleMetadata:
        """Returns the module metadata."""
        ...

    def register_routes(self, app: FastAPI) -> None:
        """Registers the FastAPI routers to be mounted for this module."""
        ...

    def register_dependencies(self, container: Any) -> None:
        """Registers module-specific dependencies in the DI container."""
        ...

    def register_health_checks(self) -> dict[str, Callable[[], Awaitable[Any]]]:
        """Returns a dictionary of health check functions for this module."""
        ...

    def register_migrations(self) -> None:
        """Registers Alembic migration paths for the module."""
        ...

    def register_seeders(self) -> None:
        """Registers database seeders for the module."""
        ...

    def register_jobs(self) -> None:
        """Registers background/cron jobs for the module."""
        ...

    async def on_startup(self) -> None:
        """Hook called during application startup lifecycle."""
        ...

    async def on_shutdown(self) -> None:
        """Hook called during application shutdown lifecycle."""
        ...


class ModuleRegistry:
    """Registry to load and orchestrate modules."""
    def __init__(self) -> None:
        self._modules: list[ModuleDefinition] = []

    def register(self, module: ModuleDefinition) -> None:
        """Registers a module in the registry."""
        self._modules.append(module)
        logger.info(
            f"Registered module: {module.metadata.name} v{module.metadata.version}"
        )

    def initialize_routers(self, app: FastAPI) -> None:
        """Mounts all module routers to the FastAPI application."""
        for module in self._modules:
            module.register_routes(app)

    def initialize_dependencies(self, container: Any) -> None:
        """Registers dependencies for all modules."""
        for module in self._modules:
            module.register_dependencies(container)

    def initialize_migrations(self) -> None:
        """Registers migrations for all modules."""
        for module in self._modules:
            module.register_migrations()

    def initialize_seeders(self) -> None:
        """Registers seeders for all modules."""
        for module in self._modules:
            module.register_seeders()

    def initialize_jobs(self) -> None:
        """Registers background jobs for all modules."""
        for module in self._modules:
            module.register_jobs()

    async def run_startup_hooks(self) -> None:
        """Runs the startup hooks for all modules."""
        for module in self._modules:
            try:
                await module.on_startup()
            except Exception as e:
                logger.error(f"Module {module.metadata.name} failed startup: {e}")

    async def run_shutdown_hooks(self) -> None:
        """Runs the shutdown hooks for all modules."""
        for module in reversed(self._modules):
            try:
                await module.on_shutdown()
            except Exception as e:
                logger.error(f"Module {module.metadata.name} failed shutdown: {e}")

# Global registry instance
module_registry = ModuleRegistry()
