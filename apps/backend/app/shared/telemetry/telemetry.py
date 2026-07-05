from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor

from app.core.config import AppSettings

_tracer_provider: TracerProvider | None = None
_meter_provider: MeterProvider | None = None


def get_tracer(name: str) -> trace.Tracer:
    """Retrieve an OpenTelemetry Tracer.

    Acts as a wrapper helper so business modules do not directly depend on the SDK.
    """
    return trace.get_tracer(name)


def get_meter(name: str) -> metrics.Meter:
    """Retrieve an OpenTelemetry Meter.

    Acts as a wrapper helper so business modules do not directly depend on the SDK.
    """
    return metrics.get_meter(name)


def setup_telemetry(settings: AppSettings) -> None:
    """Bootstraps OpenTelemetry Tracing and Metrics configurations.

    Args:
        settings: The active application AppSettings instance.
    """
    global _tracer_provider, _meter_provider

    resource = Resource.create(attributes={
        "service.name": settings.telemetry.service_name,
        "environment": settings.env
    })

    # Initialize TracerProvider
    tracer_provider = TracerProvider(resource=resource)

    # Configure OTLP Exporter if target endpoint is declared
    if settings.telemetry.endpoint:
        trace_exporter = OTLPSpanExporter(endpoint=settings.telemetry.endpoint)
        span_processor: SimpleSpanProcessor | BatchSpanProcessor
        if settings.env.lower() == "development":
            span_processor = SimpleSpanProcessor(trace_exporter)
        else:
            span_processor = BatchSpanProcessor(trace_exporter)
        tracer_provider.add_span_processor(span_processor)

    trace.set_tracer_provider(tracer_provider)
    _tracer_provider = tracer_provider

    # Initialize MeterProvider
    metric_readers = []
    if settings.telemetry.endpoint:
        metric_exporter = OTLPMetricExporter(endpoint=settings.telemetry.endpoint)
        reader = PeriodicExportingMetricReader(metric_exporter)
        metric_readers.append(reader)

    meter_provider = MeterProvider(resource=resource, metric_readers=metric_readers)
    metrics.set_meter_provider(meter_provider)
    _meter_provider = meter_provider


def shutdown_telemetry() -> None:
    """Cleanly flushes and shuts down OpenTelemetry providers."""
    global _tracer_provider, _meter_provider
    if _tracer_provider:
        _tracer_provider.shutdown()
        _tracer_provider = None
    if _meter_provider:
        _meter_provider.shutdown()
        _meter_provider = None


def flush() -> None:
    """Flushes active telemetry span and metric providers."""
    global _tracer_provider, _meter_provider
    if _tracer_provider:
        _tracer_provider.force_flush()
    if _meter_provider:
        _meter_provider.force_flush()


def shutdown() -> None:
    """Gracefully shuts down active telemetry providers."""
    shutdown_telemetry()
