from abc import ABC
from typing import Any, Generic, TypeVar

ID = TypeVar("ID")

class Entity(ABC, Generic[ID]):
    """Base class for Domain Entities.
    
    Purpose:
        Represents a domain concept that has a unique identity that persists across state changes.
        Unlike Value Objects, Entities are not defined by their attributes but by their ID. Two
        Entities with the same ID but different attributes are considered the same entity instance.
        
    Responsibilities:
        - Maintain and protect a unique identity (`id`).
        - Enforce identity-based equality (`__eq__`, `__hash__`).
        - Ensure identifier immutability after construction.
        
    Usage Rules:
        - Inherit from this class and parameterize the ID type (e.g., `Entity[UUID]`).
        - The `id` property is read-only. Avoid hacking/overriding `_id` directly.
    """
    def __init__(self, id: ID):
        self._id = id

    @property
    def id(self) -> ID:
        """The immutable unique identity of the Entity."""
        return self._id

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        return hash((self.__class__, self.id))
