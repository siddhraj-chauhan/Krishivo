"""Database health check reporter."""

import logging
import time
from typing import Any

from sqlalchemy import text

from app.infrastructure.database.session import session_manager
from app.shared.interfaces.clock import Clock
from app.shared.interfaces.health import HealthReport, HealthReporter, HealthStatus
from app.shared.utils.clock import SystemClock

logger = logging.getLogger(__name__)


class DatabaseHealthReporter(HealthReporter):
    """Health reporter verifying database readiness.

    Validates engine connectivity, session instantiation, and transaction lifecycle.
    """

    def __init__(self, clock: Clock | None = None) -> None:
        self.clock = clock or SystemClock()

    async def check_health(self) -> HealthReport:
        start_time = time.perf_counter()

        status = HealthStatus.HEALTHY
        diagnostics: dict[str, Any] = {}
        details: dict[str, Any] = {}
        db_version = "PostgreSQL (Active Engine Pool)"

        try:
            # 1. Validate session creation
            session = session_manager.get_session()
            diagnostics["session_created"] = True

            # 2. Validate connectivity and query execution in a transaction context
            async with session, session.begin():
                result = await session.execute(text("SELECT 1"))
                val = result.scalar()
                if val != 1:
                    raise ValueError(
                        f"Database check returned unexpected value: {val}"
                    )

                # Fetch database version
                version_result = await session.execute(text("SELECT version()"))
                db_version = str(version_result.scalar())

                diagnostics["query_executed"] = True
                diagnostics["transaction_active"] = session.in_transaction()

            diagnostics["transaction_lifecycle_ok"] = True

            # Fetch connection pool metrics
            details["pool"] = await session_manager.health_diagnostics()
        except Exception as e:
            logger.error(f"Database readiness health check failed: {e}", exc_info=True)
            status = HealthStatus.UNHEALTHY
            diagnostics["error"] = str(e)
            diagnostics["session_created"] = diagnostics.get("session_created", False)
            diagnostics["query_executed"] = diagnostics.get("query_executed", False)
            diagnostics["transaction_lifecycle_ok"] = False

        latency = (time.perf_counter() - start_time) * 1000.0

        return HealthReport(
            component_name="database",
            status=status,
            latency_ms=latency,
            checked_at=self.clock.now(),
            version=db_version,
            diagnostics=diagnostics,
            details=details,
        )
