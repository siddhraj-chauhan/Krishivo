from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol, TypeVar
from uuid import UUID

from app.shared.ddd.event import DomainEvent


@dataclass(frozen=True, slots=True)
class EventEnvelope:
    """Wraps a DomainEvent with system-level routing and correlation metadata.

    Ensures tracing context and transaction markers are carried over.
    """
    event_id: UUID
    occurred_at: datetime
    correlation_id: str
    causation_id: str
    payload: DomainEvent
    metadata: dict[str, Any] = field(default_factory=dict)


T = TypeVar("T", bound=DomainEvent, contravariant=True)


class EventHandler(Protocol[T]):
    """Protocol for async domain event handlers."""

    async def __call__(self, event: T) -> None:
        """Process a matching domain event asynchronously."""
        ...


class EventBus(Protocol):
    """Abstract Event Bus contract to support module event dispatching.

    Decouples domain event publishing from specific messaging middleware
    (e.g., in-memory queues, Kafka, RabbitMQ).
    """

    async def publish(self, event: DomainEvent) -> None:
        """Publish a single domain event to all registered subscribers."""
        ...

    async def publish_many(self, events: list[DomainEvent]) -> None:
        """Publish a list of domain events to all registered subscribers."""
        ...

    def subscribe(
        self, event_type: type[DomainEvent], handler: EventHandler[Any]
    ) -> None:
        """Register a handler callback for a specific event type."""
        ...

    def unsubscribe(
        self, event_type: type[DomainEvent], handler: EventHandler[Any]
    ) -> None:
        """Deregister an existing handler callback."""
        ...
