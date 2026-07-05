# ADR-003: Async SQLAlchemy

## Status
Accepted

## Context
High-performance backend requests in India's agricultural OS will involve concurrent queries. Traditional blocking database calls block the event loop, decreasing throughput.

## Decision
We will use **SQLAlchemy 2.0 with asyncio** and the `asyncpg` driver for PostgreSQL database interactions.
- All database engine connections and sessions will be managed asynchronously.
- Session context will be controlled via dependency injection and lifecycle hooks.

## Consequences
- High request throughput and non-blocking I/O.
- Strict requirement to write async queries (`select`, `execute`, etc.) in the infrastructure adapters.
