from datetime import datetime
from typing import Any
from uuid import UUID, uuid4


class DomainEvent:
    """Base class for all Domain Events.

    Purpose:
        Captures occurrences that are meaningful to the business domain. They represent
        something that has already happened in the system (past tense). Used to decouple
        modules and propagate changes across aggregate boundaries.

    Responsibilities:
        - Maintain unique event identifier (`event_id`).
        - Track the precise time the event occurred (`occurred_at`).
        - Host generic extensible event execution metadata dictionary (`metadata`).

    Usage Rules:
        - Inherit from this class and name subclasses in the past tense
          (e.g., `FarmerRegisteredEvent`).
        - Custom payload data should be defined as standard instance
          attributes in subclasses.
    """
    def __init__(
        self,
        event_id: UUID | None = None,
        occurred_at: datetime | None = None,
        metadata: dict[str, Any] | None = None,
    ):
        self.event_id: UUID = event_id or uuid4()
        # Ensure occurred_at is strictly supplied by the caller/factory
        # using a valid Clock implementation.
        if occurred_at is None:
            raise ValueError("occurred_at must be explicitly provided.")
        self.occurred_at: datetime = occurred_at
        self.metadata: dict[str, Any] = metadata or {}
