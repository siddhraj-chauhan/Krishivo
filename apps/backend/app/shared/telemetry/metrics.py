import time
from collections.abc import Generator, Mapping
from typing import Any

from opentelemetry import metrics

from app.shared.telemetry.telemetry import get_meter


def _get_meter() -> metrics.Meter:
    """Lazily retrieves the application meter instance."""
    return get_meter("krishivo-metrics")


class Counter:
    """OpenTelemetry Counter metric wrapper."""
    def __init__(self, name: str, description: str = "", unit: str = ""):
        self._name = name
        self._description = description
        self._unit = unit
        self._counter: Any = None

    def add(
        self, value: int | float, attributes: Mapping[str, Any] | None = None
    ) -> None:
        """Add to counter value, initializing the counter lazily if needed."""
        if self._counter is None:
            self._counter = _get_meter().create_counter(
                name=self._name,
                description=self._description,
                unit=self._unit,
            )
        self._counter.add(value, attributes or {})


class Histogram:
    """OpenTelemetry Histogram metric wrapper."""
    def __init__(self, name: str, description: str = "", unit: str = ""):
        self._name = name
        self._description = description
        self._unit = unit
        self._histogram: Any = None

    def record(
        self, value: int | float, attributes: Mapping[str, Any] | None = None
    ) -> None:
        """Record histogram value, initializing the histogram lazily if needed."""
        if self._histogram is None:
            self._histogram = _get_meter().create_histogram(
                name=self._name,
                description=self._description,
                unit=self._unit,
            )
        self._histogram.record(value, attributes or {})


class Gauge:
    """OpenTelemetry Gauge metric wrapper."""
    def __init__(self, name: str, description: str = "", unit: str = ""):
        self._name = name
        self._description = description
        self._unit = unit
        self._value = 0.0
        self._attributes: Mapping[str, Any] = {}
        self._gauge: Any = None

    def _callback(
        self, _options: metrics.CallbackOptions
    ) -> Generator[metrics.Observation]:
        yield metrics.Observation(self._value, self._attributes)

    def set(self, value: float, attributes: Mapping[str, Any] | None = None) -> None:
        """Set gauge value, initializing the gauge lazily if needed."""
        self._value = value
        self._attributes = attributes or {}
        if self._gauge is None:
            self._gauge = _get_meter().create_observable_gauge(
                name=self._name,
                callbacks=[self._callback],
                description=self._description,
                unit=self._unit,
            )


class Timer:
    """Timer wrapper to measure block execution durations using a Histogram."""
    def __init__(
        self, histogram: Histogram, attributes: Mapping[str, Any] | None = None
    ):
        self._histogram = histogram
        self._attributes = attributes or {}
        self._start_time: float | None = None

    def __enter__(self) -> "Timer":
        self._start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._start_time is not None:
            # Convert elapsed seconds to milliseconds
            duration = (time.perf_counter() - self._start_time) * 1000.0
            self._histogram.record(duration, self._attributes)
