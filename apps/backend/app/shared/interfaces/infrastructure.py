from typing import Protocol

from app.shared.interfaces.health import HealthReport


class InfrastructureComponent(Protocol):
    """Protocol defining lifecycle and health contracts of infrastructure services.

    All components backing the main application (e.g., Databases, Caches,
    Object Storage) must satisfy this lifecycle interface.
    """
    async def startup(self) -> None:
        """Establish connections and initialize connections/pools."""
        ...

    async def shutdown(self) -> None:
        """Tear down and close connections/pools cleanly."""
        ...

    async def ping(self) -> bool:
        """Quick check to verify service status."""
        ...

    async def health(self) -> HealthReport:
        """Perform a comprehensive health check and return a detailed report."""
        ...
