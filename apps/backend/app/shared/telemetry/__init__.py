"""Shared Telemetry package offering OpenTelemetry tracing and custom metrics."""

from app.shared.telemetry.metrics import Counter, Gauge, Histogram, Timer
from app.shared.telemetry.telemetry import (
    flush,
    get_meter,
    get_tracer,
    setup_telemetry,
    shutdown,
    shutdown_telemetry,
)

__all__ = [
    "Counter",
    "Gauge",
    "Histogram",
    "Timer",
    "flush",
    "get_meter",
    "get_tracer",
    "setup_telemetry",
    "shutdown",
    "shutdown_telemetry",
]
