"""System metadata and build environment information helper."""

import os
import sys
from dataclasses import dataclass
from datetime import datetime

from app.shared.interfaces.clock import Clock


@dataclass(frozen=True, slots=True)
class SystemInformation:
    """Provides build and runtime metadata for the application."""

    application_name: str
    version: str
    git_sha: str
    build_timestamp: datetime
    python_version: str
    environment: str

    @classmethod
    def load(
        cls,
        service_name: str = "krishivo-backend",
        env: str = "development",
        clock: Clock | None = None,
    ) -> "SystemInformation":
        """Loads system metadata from environment variables and system properties."""
        from app.shared.utils.clock import SystemClock

        actual_clock: Clock = clock or SystemClock()
        app_version = os.environ.get("APP_VERSION", "0.1.0")
        git_sha = os.environ.get("GIT_SHA", "unknown")

        raw_timestamp = os.environ.get("BUILD_TIMESTAMP")
        if raw_timestamp:
            try:
                build_time = datetime.fromisoformat(raw_timestamp)
            except ValueError:
                build_time = actual_clock.now()
        else:
            build_time = actual_clock.now()

        return cls(
            application_name=service_name,
            version=app_version,
            git_sha=git_sha,
            build_timestamp=build_time,
            python_version=sys.version,
            environment=env,
        )
