# CQRS Architecture

The Krishivo platform enforces Command Query Responsibility Segregation (CQRS) to scale read and write operations independently and keep business logic isolated.

## The CQRS Pipeline

Every interaction with the core domain passes through a Pipeline driven by the `CommandBus` or `QueryBus`. This pipeline is extensible via **Behaviors** (Middlewares).

### Sequence of Behaviors

```mermaid
sequenceDiagram
    participant API as API / Controller
    participant Bus as CQRS Bus
    participant Log as LoggingBehavior
    participant Val as ValidationBehavior
    participant Auth as AuthorizationBehavior
    participant Metrics as MetricsBehavior
    participant Tx as TransactionBehavior
    participant Handler as CQRS Handler
    participant UoW as UnitOfWork

    API->>Bus: execute(Command)
    Bus->>Log: forward
    Log->>Val: validate request
    Val->>Auth: check permissions
    Auth->>Metrics: start timer
    Metrics->>Tx: forward
    Tx->>Handler: invoke handle()
    Handler->>Tx: CommandResult
    Tx->>UoW: commit()
    UoW->>Tx: success
    Tx->>Metrics: stop timer
    Metrics->>Auth: return
    Auth->>Val: return
    Val->>Log: return
    Log->>Bus: return
    Bus->>API: return CommandResult
```

### Supported Behaviors

| Behavior | Purpose |
|----------|---------|
| **LoggingBehavior** | Intercepts commands/queries, logs the start, end, and failure contexts. |
| **ValidationBehavior** | Strictly validates incoming Pydantic commands/queries before reaching domain handlers. |
| **AuthorizationBehavior** | Ensures the currently authenticated `AuthenticationContext` possesses the required roles to execute the request. |
| **MetricsBehavior** | Records APM metrics (like OpenTelemetry spans) around handler execution times. |
| **TransactionBehavior** | Injects the `UnitOfWork` context, automatically handling commits, rollbacks, and Domain Event dispatching. |

## Handler Registry

The `CommandBus` and `QueryBus` are decoupled from the underlying Dependency Injection mechanism using a `HandlerRegistry`. 

```python
class HandlerRegistry(Protocol):
    def register(self, request_type: type[Any], handler_type: type[Any]) -> None: ...
    def resolve(self, request_type: type[Any]) -> Any: ...
```

This ensures the Buses only care about routing, while the Container manages the lifecycle (transient vs singleton) of the handlers themselves.
