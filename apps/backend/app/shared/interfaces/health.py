from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol


class HealthStatus(StrEnum):
    """The status level of a component health check."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


def _get_default_checked_at() -> datetime:
    from app.shared.utils.clock import SystemClock
    return SystemClock().now()


@dataclass(slots=True)
class HealthReport:
    """Detailed health evaluation report for a single system component."""

    component_name: str
    status: HealthStatus
    latency_ms: float = 0.0
    checked_at: datetime = field(default_factory=_get_default_checked_at)
    version: str | None = None
    dependencies: list[dict[str, Any]] = field(default_factory=list)
    diagnostics: dict[str, Any] = field(default_factory=dict)
    # Preserve original fields for backward-compatibility
    description: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.dependencies is None:
            self.dependencies = []
        if self.diagnostics is None:
            self.diagnostics = {}
        if self.details is None:
            self.details = {}

    @property
    def component(self) -> str:
        """Alias for component_name to ensure backward compatibility."""
        return self.component_name

    @property
    def timestamp(self) -> datetime:
        """Alias for checked_at to ensure backward compatibility."""
        return self.checked_at

    @property
    def latency(self) -> float:
        """Alias for latency_ms to support latency name variation."""
        return self.latency_ms


class HealthReporter(Protocol):
    """Protocol for components that are capable of reporting their internal health."""

    async def check_health(self) -> HealthReport:
        """Perform a check and return a component HealthReport."""
        ...
