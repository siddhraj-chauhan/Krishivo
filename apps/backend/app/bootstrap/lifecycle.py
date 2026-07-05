"""Application bootstrap lifecycle hooks and process orchestration."""

import logging
from typing import ClassVar

from app.core.config import AppSettings
from app.shared.logging.logging import LoggingManager
from app.shared.telemetry.telemetry import (
    setup_telemetry,
    shutdown_telemetry,
)

logger = logging.getLogger(__name__)


class ApplicationLifecycle:
    """Orchestrates application-level startup and shutdown processes."""

    _initialized: ClassVar[bool] = False

    @classmethod
    def startup(cls, settings: AppSettings) -> None:
        """Starts up all foundational infrastructure and platform capabilities."""
        if cls._initialized:
            logger.warning("Application lifecycle startup already invoked.")
            return

        # Configure Logging
        LoggingManager.configure(settings)

        # Configure Telemetry
        setup_telemetry(settings)

        logger.info("Application lifecycle foundation successfully initialized.")
        cls._initialized = True

    @classmethod
    def shutdown(cls) -> None:
        """Gracefully shuts down application logging and telemetry."""
        if not cls._initialized:
            logger.warning(
                "Application lifecycle shutdown invoked but not initialized."
            )
            return

        logger.info("Initiating application lifecycle shutdown...")

        # Clean context and registry states
        from app.shared.context.context import RequestContextManager
        from app.shared.system.health_registry import health_registry

        RequestContextManager.clear()
        health_registry.clear()

        # Shutdown Telemetry
        shutdown_telemetry()

        # Shutdown Logging
        LoggingManager.shutdown()

        cls._initialized = False

