"""Domain-Driven Design (DDD) building blocks package."""

from app.shared.ddd.aggregate_root import AggregateRoot
from app.shared.ddd.domain_service import DomainService
from app.shared.ddd.entity import Entity
from app.shared.ddd.event import DomainEvent
from app.shared.ddd.result import Result
from app.shared.ddd.specification import Specification
from app.shared.ddd.value_object import ValueObject

__all__ = [
    "AggregateRoot",
    "DomainEvent",
    "DomainService",
    "Entity",
    "Result",
    "Specification",
    "ValueObject",
]
