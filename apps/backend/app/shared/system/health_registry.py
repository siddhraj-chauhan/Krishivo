"""Registry for coordinating and aggregating system health status."""

import asyncio
from typing import Any

from app.shared.interfaces.health import HealthReport, HealthReporter, HealthStatus


class HealthRegistry(HealthReporter):
    """Tracks and evaluates the health state of registered infrastructure components.

    Coordinates concurrent health checks for all registered dependency components
    and returns a combined readiness state.
    """

    def __init__(self) -> None:
        self._reporters: dict[str, HealthReporter] = {}

    def register(self, name: str, reporter: HealthReporter) -> None:
        """Register a component to be tracked in readiness checks."""
        self._reporters[name] = reporter

    def unregister(self, name: str) -> None:
        """Remove a component from readiness tracking."""
        self._reporters.pop(name, None)

    def clear(self) -> None:
        """Clear all registered components."""
        self._reporters.clear()

    def components(self) -> list[str]:
        """Returns a list of all registered component names."""
        return list(self._reporters.keys())

    def is_registered(self, name: str) -> bool:
        """Checks if a component is registered by name."""
        return name in self._reporters

    async def check_health(self) -> HealthReport:
        """Query all registered components and compile an aggregate HealthReport."""
        if not self._reporters:
            return HealthReport(
                status=HealthStatus.HEALTHY,
                component_name="readiness",
                details={"message": "No infrastructure components registered."},
            )

        names = list(self._reporters.keys())
        tasks = [self._reporters[name].check_health() for name in names]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        aggregate_status = HealthStatus.HEALTHY
        details: dict[str, Any] = {}

        for name, result in zip(names, results, strict=True):
            if isinstance(result, HealthReport):
                details[name] = {
                    "status": result.status.value,
                    "component": result.component,
                    "details": result.details,
                }

                # Health status precedence: UNHEALTHY > DEGRADED > HEALTHY
                if result.status == HealthStatus.UNHEALTHY:
                    aggregate_status = HealthStatus.UNHEALTHY
                elif (
                    result.status == HealthStatus.DEGRADED
                    and aggregate_status != HealthStatus.UNHEALTHY
                ):
                    aggregate_status = HealthStatus.DEGRADED
            else:
                aggregate_status = HealthStatus.UNHEALTHY
                details[name] = {
                    "status": "UNHEALTHY",
                    "error": str(result),
                }

        return HealthReport(
            status=aggregate_status,
            component_name="readiness",
            details=details,
        )


# Centralized singleton instance for infrastructure auto-registration
health_registry = HealthRegistry()
