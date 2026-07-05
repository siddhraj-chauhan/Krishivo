from typing import Generic, List, Tuple, TypeVar
from app.shared.ddd.entity import Entity
from app.shared.ddd.event import DomainEvent

ID = TypeVar("ID")

class AggregateRoot(Entity[ID], Generic[ID]):
    """Base class for Aggregate Roots.
    
    Purpose:
        An Aggregate is a cluster of associated objects that we treat as a unit for data changes.
        The Aggregate Root is the gatekeeper entity of the aggregate boundary. External consumers
        can only reference the Aggregate Root by its ID, and all state mutations inside the aggregate
        must flow through the root.
        
    Responsibilities:
        - Maintain transaction consistency boundaries for its internal hierarchy.
        - Record and manage Domain Events (`DomainEvent`) that describe state modifications.
        - Provide read-only access to recorded domain events as an immutable tuple.
        
    Usage Rules:
        - Inherit from this class and parameterize the ID type.
        - Trigger domain events inside the aggregate using `self.record_event(event)`.
        - The event publisher/unit of work should clear events using `self.clear_events()` post-dispatch.
    """
    def __init__(self, id: ID):
        super().__init__(id)
        self._domain_events: List[DomainEvent] = []

    @property
    def domain_events(self) -> Tuple[DomainEvent, ...]:
        """Return an immutable tuple of the recorded domain events."""
        return tuple(self._domain_events)

    def record_event(self, event: DomainEvent) -> None:
        """Record a domain event to be dispatched later."""
        self._domain_events.append(event)

    def clear_events(self) -> None:
        """Clear all recorded domain events."""
        self._domain_events.clear()
