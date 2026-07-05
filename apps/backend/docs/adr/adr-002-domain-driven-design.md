# ADR-002: Domain-Driven Design

## Status
Accepted

## Context
Agricultural systems require modeling complex business relationships (farmers, crops, weather, logic engines). We need a consistent, framework-independent way of modeling these business domains to keep them pure and maintainable.

## Decision
We will use **Domain-Driven Design (DDD)** primitives to structure the business domains.
- We will define base classes for DDD concepts inside `app/shared/ddd/`: `Entity`, `AggregateRoot`, `ValueObject`, `DomainEvent`, `DomainService`, `Specification`, `Result`.
- The domain layers of all modules must be pure Python and remain completely decoupled from databases or frameworks (e.g., FastAPI, SQLAlchemy, Redis).

## Consequences
- Clean separation of business rules and external details.
- Standardized primitive implementations across the entire backend monorepo.
- Better testability of business operations without mocking databases.
