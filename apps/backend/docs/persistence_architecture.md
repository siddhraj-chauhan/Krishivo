# Persistence Architecture: Krishivo Backend Platform

This document describes the design, patterns, and guidelines of the Krishivo Persistence Foundation (PR-005).

---

## 1. Architectural Overview

The Krishivo persistence layer is designed to support **Vertical Slice Architecture (VSA)**, **Domain-Driven Design (DDD)**, and **SQLAlchemy 2.0 Async** best practices. It cleanly decouples business domain layers from infrastructure-level persistence details.

```mermaid
graph TD
    Domain[Pure Domain Layer] -->|Contracts| SharedPersistence[Shared Persistence Kernel]
    SharedPersistence -->|Implements| InfraRepo[SQLAlchemy Repositories]
    InfraRepo -->|Queries| SQLAModels[SQLAlchemy Declarative Models]
    SQLAModels -->|Schema| PG[(PostgreSQL)]
    
    UoWContract[UnitOfWork Protocol] -->|Implements| SqlAlchemyUoW[SqlAlchemyUnitOfWork]
    SqlAlchemyUoW -->|Session| PG
```

---

## 2. Shared Kernel Abstractions (`app/shared/persistence/`)

Abstractions reside in the Shared Kernel to ensure downstream domain slices can define domain-specific interfaces without referencing SQLAlchemy.

### A. Repositories (`repository.py`)
Standardizes access patterns for domain entities.

> [!IMPORTANT]
> **Domain Return Value Constraint**: To preserve domain purity, repositories **must** return Domain Entities rather than database-specific ORM models. The mapping between ORM models and Domain entities is handled by the repository using a mapper.

* **`ReadRepository[EntityT, ID]`**: Defines search capabilities (`get_by_id`, `list`, `exists`, `count`).
* **`WriteRepository[EntityT]`**: Defines write operations (`add`, `update`, `delete`).
* **`Repository[EntityT, ID]`**: Extends both `ReadRepository` and `WriteRepository`.

### B. Unit of Work (`unit_of_work.py`)
The `UnitOfWork` protocol coordinates transaction boundaries. It ensures that multiple repository modifications commit or roll back together as a single transactional unit.

### C. Pagination (`pagination.py`)
Standardizes request bounds and outputs for query paginations:
* **`PageRequest`**: Captures requested `page` and `size`, calculating database `offset`. Includes guardrails enforcing page boundaries.
* **`PageResult`**: Wraps the resulting items with count statistics (`total`, `page`, `size`, `total_pages`, `has_next`, `has_previous`).

### D. Mapper (`mapper.py`)
Scaffolds translation between pure Python Domain Entities and SQLAlchemy ORM models:
* `to_domain(orm: ORM) -> Domain`
* `to_orm(domain: Domain) -> ORM`

---

## 3. Infrastructure Layer (`app/infrastructure/database/`)

Concrete database implementations utilize SQLAlchemy 2.0 and the asynchronous `asyncpg` driver.

### A. Asynchronous Engine & Pool Connection (`engine.py` & `session.py`)
A single, global `DatabaseSessionManager` initializes the database engine and provides async session makers. 
* **Connection Pooling**: Uses SQLAlchemy connection pool options (`pool_size`, `max_overflow`, `pool_timeout`, `pool_recycle`, `pool_pre_ping`).
* **Isolation Level**: Defaults to `READ COMMITTED`.
* **Statement Timeout**: Automatically sets command execution limits on database actions (defaults to 30 seconds).

### B. Database Session Dependency Injection
* `get_db_session()`: FastAPI dependency that opens a connection session and yields it, guaranteeing session disposal on request completion.
* `get_unit_of_work()`: FastAPI dependency yielding `SqlAlchemyUnitOfWork`. Downstream services depend on UoW rather than raw database sessions.

### C. Transaction Manager (`transaction.py`)
`SqlAlchemyUnitOfWork` handles transactions using async context managers:
* **Nested Transactions**: Supported via `begin_nested()` when a transaction is already active (using database SAVEPOINTs).
* **Rollback & Commit**: Automatically rolls back on exceptions, committing only upon successful execution.
* **State Check Helpers**: `is_active()` and `in_transaction()` query session states.

---

## 4. Database Models & Mixins (`app/infrastructure/database/base.py`)

All ORM entities inherit from `BaseModel` which combines several focused mixins:

1. **UUID Primary Keys**: Evaluates unique IDs utilizing the globally configured `IdentifierStrategy` (defaults to random `Uuidv4IdentifierStrategy`).
2. **TimestampMixin**: Manages `created_at` and `updated_at` time tracking automatically using the synchronized `Clock` abstraction.
3. **SoftDeleteMixin**: Exposes `deleted_at` and `deleted_by` fields.
   - Calling `delete()` flags the record as inactive.
   - Calling `restore()` makes the record active.
   - The repository automatically filters out soft-deleted records from standard queries.
4. **OptimisticLockMixin**: Supports optimistic concurrency control via a `version` column. SQLAlchemy automatically raises `StaleDataError` if an update is executed against a modified/stale record version.
5. **AuditMixin**: Tracks creation and update events (`created_by`, `updated_by`).

### Metadata Naming Conventions (`naming.py`)
Defines standardized formats for foreign keys, primary keys, check constraints, unique constraints, and indexes to guarantee Alembic generates consistent, clean migration files:
```python
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
```

---

## 5. Migration Workflow (Alembic)

Migrations are stored under `migrations/` and run asynchronously. 

### Configuration
Alembic is configured (`migrations/env.py`) with:
* `compare_type=True` (detects column type changes).
* `compare_server_default=True` (detects default value changes).
* Constraint naming conventions bound to declarative base metadata.

### Developer Commands (Taskfile)
Standard CLI actions are available from the repository root:
* `task migrate`: Upgrade database schemas to latest version (`head`).
* `task revision -- <message>`: Generate a new migration script using auto-detect changes.
* `task downgrade -- <revision>`: Revert database state (defaults to `-1`).
* `task reset-db`: Re-migrates database from scratch (downgrades to base, then upgrades to head).
* `task seed`: Executes developer seeding scripts.

---

## 6. Health & Lifecycle Integration

### Application Lifecycle
During application boot (`ApplicationLifecycle.startup`), the database is registered to ensure it is ready:
1. Instantiates `DatabaseSessionManager` engine and pool.
2. Registers `DatabaseHealthReporter` in the health registry.
3. Disposes of connection pools cleanly during teardown (`ApplicationLifecycle.shutdown`).

### Health Check Integrity (`health.py`)
The database health check evaluates readiness by executing:
* Engine connection checks.
* Database session creation verification.
* Simple query executions (`SELECT 1`) inside a transactional context.
