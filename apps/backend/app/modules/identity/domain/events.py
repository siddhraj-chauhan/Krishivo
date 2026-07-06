"""Domain Events for the Identity Module."""

from dataclasses import dataclass
from datetime import datetime

from app.shared.ddd.event import DomainEvent


@dataclass(frozen=True)
class UserRegisteredEvent(DomainEvent):
    """Event emitted when a new user registers."""
    user_id: str
    email: str
    registered_at: datetime
