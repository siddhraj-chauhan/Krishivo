# Observability & Shared Foundation Architecture

This document provides a technical guide to the observability and foundation layers of the Krishivo backend. It details the runtime lifecycle, architecture boundaries, and primitives used for logs, metrics, trace correlation, events, and health reporting.

---

## 1. RequestContext Lifecycle

The `RequestContext` carries execution metadata across the synchronous and asynchronous bounds of a single logical request.

### Structure & Decoupling

`RequestContext` is split into two primary concerns:
- **`CorrelationContext`**: Holds identity tokens essential for tracing and correlating transactions (`request_id`, `correlation_id`, `trace_id`, `span_id`).
- **`RequestContext`**: Composes `CorrelationContext` and appends client properties (`user_id`, `tenant_id`, `language`, `timezone`, `device_id`, `session_id`, `client_ip`, `user_agent`).

Both are implemented as **immutable dataclasses** using `@dataclass(frozen=True, slots=True)` to prevent runtime mutation side effects.

### Context Propagation

State is bound to active Python `asyncio` tasks or OS threads via standard library `contextvars`:

```mermaid
sequenceDiagram
    participant Middleware
    participant ContextManager
    participant Service
    participant Formatter

    Middleware->>ContextManager: set(context)
    ContextManager-->>Service: context available in thread-local storage
    Service->>Formatter: Log message (e.g. logging.info())
    Formatter->>ContextManager: get() to extract correlation details
    Formatter-->>Formatter: Enrich logs with request_id / trace_id
    Middleware->>ContextManager: clear() or reset() at request completion
```

- **Set**: `RequestContextManager.set(context)` binds the instance.
- **Get**: `RequestContextManager.get()` retrieves the active context from anywhere in the call stack.
- **Scope**: `RequestContextManager.scope(context)` uses a context manager (`with`) to automatically bind and clean up a context.
- **Clone**: `RequestContextManager.clone()` creates an independent shallow copy.

---

## 2. Logging Lifecycle

Krishivo employs structured log serialization with support for both human-readable console outputs (for local development) and single-line JSON streams (for production environments).

### LoggingManager

Configuration is consolidated under `LoggingManager`:
- **`configure(settings)`**: Discards existing handlers, registers formatters, overrides library logging thresholds, and initializes redaction filters.
- **`shutdown()`**: Flushes and closes standard output stream writers gracefully.
- **`reload(settings)`**: Re-evaluates configuration flags at runtime.

### Formatters & Redaction

- **`ConsoleFormatter`**: Color-codes levels and appends shortened correlation tags (e.g. `[req:req-1234, trace:trace-5678]`).
- **`JSONFormatter`**: Compiles timestamp, level, service, environment, correlation fields, stack traces, and custom extra keys into a unified JSON string.
- **Configurable Redaction**: Log payloads recursively traverse the `Redactor` to replace configured sensitive values (such as passwords, authorization headers, tokens) with `[REDACTED]`. The sensitive key list is configured via `log_redact_keys` settings.

---

## 3. Telemetry Lifecycle

Application performance tracing and metric gathering are implemented using the OpenTelemetry SDK.

### setup & Shutdown

- **`setup_telemetry(settings)`**: Instantiates OTLP trace and metrics exporters, registers providers (`TracerProvider` and `MeterProvider`), and configures periodic metric exporters.
- **`flush()`**: Flushes metrics and span queues to the OTLP daemon before shutdown.
- **`shutdown()`**: Tears down exporters and releases runtime handles.

### Lazy Metrics Initialization

To avoid module-import side effects and simplify testing, all metric wrappers (`Counter`, `Histogram`, `Gauge`, `Timer`) initialize their underlying OpenTelemetry instruments lazily on the first invocation of `add()`, `record()`, or `set()`.

---

## 4. Event Bus Responsibilities

The eventing system decouples communication across domain modules using the Mediator/Event Bus pattern.

### EventEnvelope

All domain events are wrapped in an `EventEnvelope` containing routing and correlation metadata:
- **`event_id`**: A unique UUID for deduplication and idempotency.
- **`occurred_at`**: Precise UTC timestamp indicating when the action took place.
- **`correlation_id`**: Correlation path of the transaction.
- **`causation_id`**: The ID of the event or command that triggered this event (for message lineage tracing).
- **`payload`**: The concrete `DomainEvent` subclass instance.

### Abstractions

- **`EventHandler`**: Protocol interface defining the asynchronous processing callable.
- **`EventBus`**: Protocol interface for subscribing handlers and publishing envelopes or raw events.

---

## 5. Health Reporting Model

Components report status details uniformly using the health reporting primitives.

### HealthReport Fields

- **`component_name`**: Logical name of the service/client check.
- **`status`**: State enum (`HEALTHY`, `DEGRADED`, `UNHEALTHY`).
- **`latency_ms`**: Time taken to ping the target system.
- **`checked_at`**: Precise timestamp of evaluation.
- **`version`**: Pinned version identifier of the database or downstream system.
- **`dependencies`**: Dynamic list of downstream service check statuses.
- **`diagnostics`**: Extensible metadata dictionary for connection statistics or health status detail.

Any component that depends on database, redis cache, vector store, or block storage implements the `HealthReporter` protocol and registers itself for liveness or readiness probes.
