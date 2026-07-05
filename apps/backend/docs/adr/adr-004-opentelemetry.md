# ADR-004: OpenTelemetry

## Status
Accepted

## Context
Production platforms need observability to monitor response times, database latency, and system components in real time.

## Decision
We will integrate **OpenTelemetry** as the unified framework for system metrics and distributed tracing.
- Tracing and metric setups will be configured in `app/bootstrap/telemetry.py`.
- OpenTelemetry providers will be initialized on startup and shut down cleanly on app lifespan exit.
- Log correlation will map standard Python logs to tracer span contexts using `trace_id`.

## Consequences
- Native integration with modern tracing platforms (e.g., Jaeger, SigNoz, Datadog).
- No direct dependency on proprietary monitoring tools.
