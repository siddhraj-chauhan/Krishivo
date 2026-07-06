# Identity Architecture

The Identity Module is responsible for Authentication, Security, and Core User Management. It strictly follows Domain-Driven Design (DDD) principles.

## Module Boundaries

The Identity module is self-contained. It exposes clear input/output contracts in its `api/` and `application/` layers and implements its own `infrastructure/` persistence.
It **never** imports from other feature modules.

```mermaid
graph TD
    API[Identity API Layer] --> App[Identity Application Layer]
    App --> Domain[Identity Domain Layer]
    Domain --> Shared[Shared Kernel]
    Infra[Identity Infrastructure] --> Domain
    Infra --> Shared
```

## Aggregate Lifecycle: User Registration

```mermaid
sequenceDiagram
    participant Client
    participant Router
    participant Bus as CommandBus
    participant Handler as RegisterUserHandler
    participant Factory as UserFactory
    participant Repo as UserRepository
    participant UoW as UnitOfWork
    participant EventBus

    Client->>Router: POST /auth/register
    Router->>Bus: execute(RegisterUserCommand)
    Bus->>Handler: handle(Command)
    Handler->>Factory: create_new_user()
    Factory-->>Handler: User Aggregate (with Event)
    Handler->>Repo: add(User)
    Handler->>UoW: commit()
    UoW->>Repo: session.commit()
    UoW->>EventBus: publish(UserRegisteredEvent)
    UoW-->>Handler: success
    Handler-->>Bus: CommandResult[RegisterUserResult]
    Bus-->>Router: Envelope
    Router-->>Client: 201 Created
```

## Identity Authorization Model (Future)

Currently, the Identity module utilizes a simplified `RoleId` Value Object attached to the `User`. 

In future iterations, this will expand into a full Role-Based Access Control (RBAC) model managed by separate Aggregates:
- **Role Aggregate**: Contains permission schemas and hierarchical definitions.
- **Permission Aggregate**: Granular access control strings (e.g. `catalog:write`).
- **RoleRepository**: Stores available system roles.

## Contextual Authentication

Handlers do not instantiate the `AuthenticationContext` directly. The HTTP middleware extracts the `JWT`, builds the context, and stores it in a `ContextVar` utilizing the `ContextVarAuthenticationContextProvider`.

This prevents domain handlers from leaking infrastructure or FastAPI request context details.
