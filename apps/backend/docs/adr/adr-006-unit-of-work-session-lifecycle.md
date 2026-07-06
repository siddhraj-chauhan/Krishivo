# ADR 006: Decouple Unit of Work and Session Lifecycle

## Status
Accepted

## Context
In our persistence architecture, the `SqlAlchemyUnitOfWork` (UoW) previously managed both the *transaction* boundary (begin, commit, rollback) and the *session* lifecycle (disposing of the connection via `await session.close()` on exit). 

This design inherently coupled the two concepts. However, in modern async frameworks (like FastAPI), database sessions are typically scoped to the incoming HTTP Request via Dependency Injection (e.g., `get_db_session`). This injection layer owns the lifecycle of the session. If a Unit of Work closed the session midway through a request, it would sever the connection prematurely, causing subsequent repository operations within the same request to fail with detached session errors.

## Decision
We will strictly decouple session ownership from transaction ownership:
1. **Session Lifecycle**: Managed explicitly by the caller, the Dependency Injection container (FastAPI `Depends()`), or the `DatabaseSessionManager`.
2. **Transaction Lifecycle**: Managed exclusively by `UnitOfWork` (begin, commit, rollback). The UoW will never invoke `session.close()`.

## Consequences
- **Positive**: We can now reuse a single `AsyncSession` across multiple distinct `UnitOfWork` transactions within the same HTTP request, maximizing connection efficiency and preventing premature disconnections.
- **Negative**: Callers that manually create `AsyncSession` objects are now explicitly responsible for disposing of them via an `async with AsyncSession(...)` block or a manual `await session.close()` call. This removes the "magic" safety net previously provided by the UoW, requiring stricter developer discipline.
