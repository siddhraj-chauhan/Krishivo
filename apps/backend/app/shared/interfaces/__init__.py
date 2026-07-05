"""Shared Interfaces defining system ports and DDD protocols."""

from app.shared.interfaces.audit_logger import AuditLogger
from app.shared.interfaces.cache import Cache
from app.shared.interfaces.clock import Clock
from app.shared.interfaces.event_publisher import EventPublisher
from app.shared.interfaces.health import HealthReport, HealthReporter, HealthStatus
from app.shared.interfaces.id_generator import (
    CorrelationIdGenerator,
    IdentifierGenerator,
    RequestIdGenerator,
)
from app.shared.interfaces.infrastructure import InfrastructureComponent
from app.shared.interfaces.logger import Logger
from app.shared.interfaces.rate_limiter import RateLimiter, RateLimitPolicy
from app.shared.interfaces.storage import Storage

__all__ = [
    "AuditLogger",
    "Cache",
    "Clock",
    "CorrelationIdGenerator",
    "EventPublisher",
    "HealthReport",
    "HealthReporter",
    "HealthStatus",
    "IdentifierGenerator",
    "InfrastructureComponent",
    "Logger",
    "RateLimitPolicy",
    "RateLimiter",
    "RequestIdGenerator",
    "Storage",
]
