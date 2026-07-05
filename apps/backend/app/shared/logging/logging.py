"""Application logging configuration and lifecycle manager."""

import logging
import sys
from typing import ClassVar

from app.core.config import AppSettings
from app.shared.logging.console_formatter import ConsoleFormatter
from app.shared.logging.json_formatter import JSONFormatter
from app.shared.utils.redact import configure_redactor


class LoggingManager:
    """Manages the application logging setup and lifecycle."""

    _configured: ClassVar[bool] = False
    _settings: ClassVar[AppSettings | None] = None

    @classmethod
    def configure(cls, settings: AppSettings) -> None:
        """Configures the standard library root logger level and format handlers.

        Uses ConsoleFormatter for development and JSONFormatter for other environments.
        """
        if cls._configured:
            return

        cls._settings = settings

        # Apply configurable redaction keys
        configure_redactor(settings.log_redact_keys)

        level_name = settings.log_level.upper()
        level = getattr(logging, level_name, logging.INFO)

        root_logger = logging.getLogger()
        root_logger.setLevel(level)

        # Flush any pre-existing default handlers
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)

        # Initialize standard output console writer
        stdout_handler = logging.StreamHandler(sys.stdout)
        stdout_handler.setLevel(level)

        # Inject clock
        from app.shared.utils.clock import SystemClock
        clock = SystemClock()

        # Wire environment-specific formatter
        formatter: logging.Formatter
        if settings.env.lower() == "development":
            formatter = ConsoleFormatter(clock=clock)
        else:
            formatter = JSONFormatter(
                service=settings.telemetry.service_name,
                environment=settings.env,
                clock=clock,
            )

        stdout_handler.setFormatter(formatter)
        root_logger.addHandler(stdout_handler)

        # Adjust external libraries noise levels
        logging.getLogger("urllib3").setLevel(logging.WARNING)
        logging.getLogger("asyncio").setLevel(logging.WARNING)
        logging.getLogger("uvicorn.access").setLevel(logging.INFO)

        cls._configured = True

    @classmethod
    def shutdown(cls) -> None:
        """Gracefully shuts down standard logging handlers."""
        root_logger = logging.getLogger()
        for handler in root_logger.handlers[:]:
            handler.close()
            root_logger.removeHandler(handler)
        logging.shutdown()
        cls._configured = False
        cls._settings = None

    @classmethod
    def reload(cls, settings: AppSettings) -> None:
        """Reloads logging configurations with new settings."""
        cls._configured = False
        cls.configure(settings)


def setup_logging(settings: AppSettings) -> None:
    """Configures the standard library root logger level and format handlers.

    Exposed for backward compatibility.
    """
    LoggingManager.configure(settings)
