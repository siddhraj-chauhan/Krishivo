# HTTP Platform Foundation Architecture (PR-004)

This document provides a technical overview of the production-ready HTTP Platform Foundation for the Krishivo backend.

## 1. Request Lifecycle & Middleware Onion

All HTTP requests pass through a strictly ordered ASGI middleware pipeline (onion architecture). The ordering is designed to reject unsafe or malformed requests early while ensuring consistent logging, tracing, and rate-limiting coverage:

```mermaid
graph TD
    Client[Client Request] --> TrustedHost[TrustedHostMiddleware]
    TrustedHost --> CORS[CORSMiddleware]
    CORS --> SizeLimit[RequestSizeLimitMiddleware]
    SizeLimit --> Context[RequestContextMiddleware]
    Context --> Security[SecurityHeadersMiddleware]
    Security --> GZip[GZipMiddleware]
    GZip --> RateLimit[RateLimitingMiddleware]
    RateLimit --> Logging[RequestLoggingMiddleware]
    Logging --> Endpoint[API Endpoint / Route]
```

### Middleware Execution Order Details:
1. **TrustedHostMiddleware (Outermost)**: Rejects requests with unexpected `Host` headers early.
2. **CORSMiddleware**: Enforces cross-origin policies.
3. **RequestSizeLimitMiddleware**: Enforces body size limits (`MAX_CONTENT_LENGTH`) on both `Content-Length` headers and streamed/chunked request payloads. Rejects exceeding requests with a `413 Payload Too Large`.
4. **RequestContextMiddleware**: Injects or reads `X-Request-ID` and `X-Correlation-ID` headers, associates active OpenTelemetry trace metrics, sets the request context state, and injects performance tracking headers on return.
5. **SecurityHeadersMiddleware**: Sets security-related headers such as HSTS, Content-Security-Policy (CSP), Permissions-Policy, Referrer-Policy, and X-Content-Type-Options.
6. **GZipMiddleware**: Compresses response payloads larger than `GZIP_MIN_SIZE`.
7. **RateLimitingMiddleware**: Validates that the request key (Client IP) does not exceed the allowed rate constraints.
8. **RequestLoggingMiddleware (Innermost)**: Centrally logs request/response metadata using LoggingManager, skipping binary or multipart body serialization.

---

## 2. API Response Strategies

### Standard Success Envelope
For all successful 2xx responses targeting API routes defined with the `APIEnvelopeRoute` routing strategy, payloads are automatically structured as follows:

```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "apiVersion": "v1"
  },
  "request_id": "90e3cd72-db35-430c-ab22-bd541f4ff68e",
  "correlation_id": "4261da28-f601-4475-80fe-f4728565fbbf",
  "timestamp": "2026-07-05T08:00:00.123456Z"
}
```

### RFC 9457 Problem Details
All exceptions caught during request execution are processed by global exception handlers and return standard Problem Details responses (with `application/problem+json` media type). These are **never** wrapped in the standard success envelope:

```json
{
  "type": "about:blank",
  "title": "Validation Error",
  "status": 422,
  "detail": "Request input validation failed.",
  "instance": "/api/v1/test-endpoint",
  "request_id": "90e3cd72-db35-430c-ab22-bd541f4ff68e",
  "correlation_id": "4261da28-f601-4475-80fe-f4728565fbbf",
  "trace_id": "6a9f0270a29487c6999a0994f71a938c",
  "errors": [
    {
      "loc": ["body", "email"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    }
  ]
}
```

---

## 3. Health & Registry Architecture

Health checks are separated into liveness (confirming the process is running) and readiness (verifying system dependencies).

- **HealthRegistry (Shared Kernel)**: A thread-safe coordinator implementing the `HealthReporter` interface. Allows infrastructure components (Postgres, Redis, Minio, etc.) to register their health checks dynamically.
- **System Routes (System slice)**: Defines endpoints (`/health`, `/health/live`, `/health/ready`, `/version`). `/health/ready` aggregates the statuses of all registered reporters and returns HTTP 503 if any dependencies are degraded or unhealthy.
