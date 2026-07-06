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
    async def startup(cls, settings: AppSettings) -> None:
        """Starts up all foundational infrastructure and platform capabilities."""
        if cls._initialized:
            logger.warning("Application lifecycle startup already invoked.")
            return

        # Configure Logging
        LoggingManager.configure(settings)

        # Configure Telemetry
        setup_telemetry(settings)

        # Initialize database engine and sessions
        from app.infrastructure.database.session import session_manager

        session_manager.initialize(settings)

        # Register Database Health check
        from app.infrastructure.database.health import DatabaseHealthReporter
        from app.shared.system.health_registry import health_registry

        db_reporter = DatabaseHealthReporter()
        health_registry.register("database", db_reporter)

        # Eager check to verify connection on startup
        try:
            report = await db_reporter.check_health()
            if report.status != "healthy":
                logger.warning(f"Database initial health status: {report.status}")
            else:
                logger.info("Initial database connectivity verified successfully.")
        except Exception as e:
            logger.error(f"Failed to verify database connectivity on startup: {e}")

        logger.info("Application lifecycle foundation successfully initialized.")
        cls._initialized = True

    @classmethod
    async def shutdown(cls) -> None:
        """Gracefully shuts down application infrastructure and databases."""
        if not cls._initialized:
            logger.warning(
                "Application lifecycle shutdown invoked but not initialized."
            )
            return

        logger.info("Initiating application lifecycle shutdown...")

        # Clean context and registry states
        from app.infrastructure.database.session import session_manager
        from app.shared.context.context import RequestContextManager
        from app.shared.system.health_registry import health_registry

        RequestContextManager.clear()
        health_registry.clear()

        # Dispose database pools
        try:
            await session_manager.close()
        except Exception as e:
            logger.error(f"Failed to close database engine pool during shutdown: {e}")

        # Shutdown Telemetry
        shutdown_telemetry()

        # Shutdown Logging
        LoggingManager.shutdown()

        cls._initialized = False


