import asyncio
import json
import logging
from typing import Any
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from app.bootstrap.lifecycle import ApplicationLifecycle
from app.core.config import AppSettings
from app.shared.context.context import (
    RequestContext,
    RequestContextManager,
    get_request_context,
    request_context_scope,
)
from app.shared.ddd.event import DomainEvent
from app.shared.events.event_bus import EventEnvelope
from app.shared.interfaces.health import HealthReport, HealthStatus
from app.shared.logging.console_formatter import ConsoleFormatter
from app.shared.logging.json_formatter import JSONFormatter
from app.shared.logging.log_context import get_log_context, log_context_scope
from app.shared.logging.logging import LoggingManager
from app.shared.system.system_information import SystemInformation
from app.shared.telemetry.metrics import Counter, Gauge, Histogram, Timer
from app.shared.telemetry.telemetry import (
    flush,
    get_meter,
    get_tracer,
    setup_telemetry,
    shutdown,
)
from app.shared.utils.clock import SystemClock
from app.shared.utils.redact import (
    REDACTED_VALUE,
    configure_redactor,
    redact_sensitive_data,
)


def test_request_context_propagation() -> None:
    ctx = RequestContext.create(
        request_id="req-123",
        correlation_id="corr-456",
        user_id="user-789",
        language="en"
    )
    assert get_request_context() is None

    with request_context_scope(ctx):
        assert get_request_context() == ctx
        # Test request context manager get
        assert RequestContextManager.get() == ctx

        # Test cloning
        cloned = RequestContextManager.clone()
        assert cloned is not None
        assert cloned.request_id == ctx.request_id
        assert cloned.correlation_id == ctx.correlation_id

    assert get_request_context() is None

    # Test setting context manually
    token = RequestContextManager.set(ctx)
    assert RequestContextManager.get() == ctx
    RequestContextManager.reset(token)
    assert RequestContextManager.get() is None

    # Test clear
    RequestContextManager.set(ctx)
    RequestContextManager.clear()
    assert RequestContextManager.get() is None


@pytest.mark.asyncio
async def test_request_context_async_isolation() -> None:
    ctx1 = RequestContext.create(request_id="req-1", correlation_id="corr-1")
    ctx2 = RequestContext.create(request_id="req-2", correlation_id="corr-2")

    async def run_task(ctx: RequestContext, expected_id: str) -> None:
        with request_context_scope(ctx):
            await asyncio.sleep(0.01)
            active_ctx = get_request_context()
            assert active_ctx is not None
            assert active_ctx.request_id == expected_id

    await asyncio.gather(
        run_task(ctx1, "req-1"),
        run_task(ctx2, "req-2")
    )


def test_sensitive_data_redaction() -> None:
    payload = {
        "user": "farmer_john",
        "password": "super_secret_password",
        "nested": {
            "api_key": "api-12345",
            "safe_field": 42
        },
        "items": [
            {"secret_key": "sec-999"},
            {"name": "apple"}
        ]
    }

    redacted = redact_sensitive_data(payload)
    assert redacted["user"] == "farmer_john"
    assert redacted["password"] == REDACTED_VALUE
    assert redacted["nested"]["api_key"] == REDACTED_VALUE
    assert redacted["nested"]["safe_field"] == 42
    assert redacted["items"][0]["secret_key"] == REDACTED_VALUE
    assert redacted["items"][1]["name"] == "apple"


def test_configurable_redaction() -> None:
    configure_redactor(["custom_secret", "another_sensitive_key"])
    payload = {
        "password": "still_sensitive_because_of_default_fallback_maybe",
        "custom_secret": "my-secret-value",
        "safe": "hello"
    }
    redacted = redact_sensitive_data(payload)
    # Since configure_redactor overrides the default redactor with the specified set:
    assert redacted["custom_secret"] == REDACTED_VALUE
    assert redacted["safe"] == "hello"

    # Restore defaults to not affect other tests
    configure_redactor([
        "password", "token", "secret", "api_key", "authorization", "cookie"
    ])


def test_json_formatter() -> None:
    formatter = JSONFormatter(service="test-service", environment="test-env")
    record = logging.LogRecord(
        name="test-logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=10,
        msg="Hello World",
        args=(),
        exc_info=None
    )

    ctx = RequestContext.create(request_id="req-id-123", correlation_id="corr-id-456")
    with request_context_scope(ctx):
        formatted = formatter.format(record)
        log_json = json.loads(formatted)
        assert log_json["service"] == "test-service"
        assert log_json["environment"] == "test-env"
        assert log_json["request_id"] == "req-id-123"
        assert log_json["message"] == "Hello World"
        assert "timestamp" in log_json


def test_console_formatter() -> None:
    formatter = ConsoleFormatter()
    record = logging.LogRecord(
        name="test-logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=10,
        msg="Hello World",
        args=(),
        exc_info=None
    )

    ctx = RequestContext.create(request_id="req-id-123", correlation_id="corr-id-456")
    with request_context_scope(ctx):
        formatted = formatter.format(record)
        # Formatter colorizes and structures headers
        assert "INFO" in formatted
        assert "Hello World" in formatted
        assert "req:req-id-1" in formatted  # truncated req id tag


def test_log_context_scope() -> None:
    assert get_log_context() == {}
    with log_context_scope({"db_transaction": "tx-999"}):
        assert get_log_context() == {"db_transaction": "tx-999"}
        with log_context_scope({"nested_field": "val"}):
            expected = {"db_transaction": "tx-999", "nested_field": "val"}
            assert get_log_context() == expected
        assert get_log_context() == {"db_transaction": "tx-999"}
    assert get_log_context() == {}


def test_telemetry_setup_and_shutdown() -> None:
    settings = AppSettings(
        ENV="development",
        DEBUG=True,
        OTEL_SERVICE_NAME="test-service",
        OTEL_EXPORTER_OTLP_ENDPOINT="http://localhost:4317"
    )

    with (
        patch("app.shared.telemetry.telemetry.OTLPSpanExporter"),
        patch("app.shared.telemetry.telemetry.OTLPMetricExporter"),
    ):
        setup_telemetry(settings)

        tracer = get_tracer("test-tracer")
        meter = get_meter("test-meter")
        assert tracer is not None
        assert meter is not None

        # Test flush and shutdown hooks
        flush()
        shutdown()


def test_metrics_wrappers() -> None:
    with patch("app.shared.telemetry.metrics.get_meter") as mock_get_meter:
        mock_meter = MagicMock()
        mock_get_meter.return_value = mock_meter

        mock_counter = MagicMock()
        mock_histogram = MagicMock()
        mock_gauge = MagicMock()

        mock_meter.create_counter.return_value = mock_counter
        mock_meter.create_histogram.return_value = mock_histogram
        mock_meter.create_observable_gauge.return_value = mock_gauge

        # Counter test
        counter = Counter("test_counter", description="desc", unit="1")
        # Assert not created until add() is invoked
        assert counter._counter is None
        counter.add(5, {"attr": "val"})
        assert counter._counter is not None
        mock_counter.add.assert_called_once_with(5, {"attr": "val"})

        # Histogram test
        histogram = Histogram("test_histogram", description="desc", unit="ms")
        assert histogram._histogram is None
        histogram.record(10.5, {"attr": "val"})
        assert histogram._histogram is not None
        mock_histogram.record.assert_called_once_with(10.5, {"attr": "val"})

        # Gauge test
        gauge = Gauge("test_gauge")
        assert gauge._gauge is None
        gauge.set(42.0, {"attr": "val"})
        assert gauge._gauge is not None
        assert gauge._value == 42.0
        assert gauge._attributes == {"attr": "val"}

        # Timer test
        timer = Timer(histogram, {"attr": "val"})
        with timer:
            pass
        assert mock_histogram.record.call_count == 2


def test_logging_manager_lifecycle() -> None:
    settings = AppSettings(
        ENV="development",
        LOG_LEVEL="DEBUG",
        LOG_REDACT_KEYS=["custom1", "custom2"]
    )
    with patch("logging.getLogger") as mock_get_logger:
        mock_root = MagicMock()
        mock_root.handlers = []
        mock_get_logger.return_value = mock_root

        LoggingManager.configure(settings)
        assert LoggingManager._configured is True
        assert mock_root.addHandler.call_count == 1

        # Test idempotency: calling configure again does nothing
        LoggingManager.configure(settings)
        assert mock_root.addHandler.call_count == 1

        LoggingManager.reload(settings)
        assert mock_root.addHandler.call_count == 2

        LoggingManager.shutdown()
        assert LoggingManager._configured is False


@pytest.mark.asyncio
async def test_application_lifecycle() -> None:
    settings = AppSettings(
        ENV="development",
        LOG_LEVEL="DEBUG"
    )
    log_mgr_path = "app.shared.logging.logging.LoggingManager"
    db_sess_path = "app.infrastructure.database.session.session_manager"
    db_health_path = "app.infrastructure.database.health.DatabaseHealthReporter"
    reg_path = "app.shared.system.health_registry.health_registry"
    with (
        patch(f"{log_mgr_path}.configure") as mock_log_configure,
        patch(f"{log_mgr_path}.shutdown") as mock_log_shutdown,
        patch("app.bootstrap.lifecycle.setup_telemetry") as mock_tel_setup,
        patch("app.bootstrap.lifecycle.shutdown_telemetry") as mock_tel_shutdown,
        patch(f"{db_sess_path}.initialize") as mock_db_init,
        patch(f"{db_sess_path}.close") as mock_db_close,
        patch(f"{db_health_path}.check_health") as mock_db_health,
        patch(f"{reg_path}.register") as mock_health_reg,
        patch(f"{reg_path}.clear") as mock_health_clear,
    ):
        # Create a mock health report using a coroutine since check_health is async
        async def mock_health() -> Any:
            return MagicMock(status="healthy")
        mock_db_health.side_effect = mock_health

        await ApplicationLifecycle.startup(settings)
        assert ApplicationLifecycle._initialized is True
        mock_log_configure.assert_called_once_with(settings)
        mock_tel_setup.assert_called_once_with(settings)
        mock_db_init.assert_called_once_with(settings)
        mock_health_reg.assert_called_once()

        await ApplicationLifecycle.shutdown()
        assert ApplicationLifecycle._initialized is False
        mock_tel_shutdown.assert_called_once()
        mock_log_shutdown.assert_called_once()
        mock_db_close.assert_called_once()
        mock_health_clear.assert_called_once()


def test_system_information() -> None:
    sys_info = SystemInformation.load(service_name="test-service", env="production")
    assert sys_info.application_name == "test-service"
    assert sys_info.environment == "production"
    assert sys_info.version == "0.1.0"
    assert sys_info.git_sha == "unknown"
    assert sys_info.build_timestamp is not None
    assert sys_info.python_version is not None


def test_event_envelope() -> None:
    class MyTestEvent(DomainEvent):
        pass

    clock = SystemClock()
    event = MyTestEvent(occurred_at=clock.now())
    envelope = EventEnvelope(
        event_id=uuid4(),
        occurred_at=SystemClock().now(),
        correlation_id="corr-1",
        causation_id="cause-2",
        payload=event,
        metadata={"custom": "meta"}
    )
    assert envelope.correlation_id == "corr-1"
    assert envelope.causation_id == "cause-2"
    assert envelope.metadata == {"custom": "meta"}
    assert isinstance(envelope.payload, MyTestEvent)


def test_health_report_extended() -> None:
    clock = SystemClock()
    checked_at = clock.now()
    report = HealthReport(
        component_name="database",
        status=HealthStatus.HEALTHY,
        latency_ms=12.5,
        checked_at=checked_at,
        version="16.1",
        dependencies=[{"name": "postgres_replica", "status": "healthy"}],
        diagnostics={"active_connections": 10}
    )
    assert report.component_name == "database"
    assert report.status == HealthStatus.HEALTHY
    assert report.latency_ms == 12.5
    assert report.checked_at == checked_at
    assert report.version == "16.1"
    assert report.dependencies == [{"name": "postgres_replica", "status": "healthy"}]
    assert report.diagnostics == {"active_connections": 10}

    # Backward compatibility checks
    assert report.timestamp == checked_at
    assert report.latency == 12.5


def test_request_context_empty() -> None:
    ctx = RequestContext.empty()
    assert ctx is not None
    assert ctx.request_id == "empty"
    assert ctx.correlation_id == "empty"
    assert ctx.user_id is None
