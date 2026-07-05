# ADR-005: Repository Pattern

## Status
Accepted

## Context
Decoupling core business entities from the underlying persistence layer is key to DDD. Directly importing database models or engines in domain/application logic compromises clean boundaries.

## Decision
We will enforce the **Repository Pattern** using dependency inversion:
- Define specific repository protocol interfaces inside domain/application layers (e.g. in future modules).
- Write concrete repository implementations inside the module's `infrastructure/` folder.
- Do not implement a generic repository; repositories must map explicitly to aggregate boundaries.

## Consequences
- The domain layer remains pure and unaware of PostgreSQL or SQL.
- Ease of swapping data stores or utilizing mock implementations for testing.
