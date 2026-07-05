from abc import ABC, abstractmethod
from typing import TypeVar

T = TypeVar("T")

class Specification[T](ABC):
    """Base class for the Specification pattern.

    Purpose:
        Encapsulates a business validation rule or querying logic as a
        reusable unit. This enables reusability of complex conditions,
        decoupling logic from entities, and combining conditions using
        logical operators (AND, OR, NOT).

    Responsibilities:
        - Validate if a candidate domain object satisfies the condition.
        - Provide composite builder operations (`and_`, `or_`, `not_`).

    Usage Rules:
        - Inherit from this class and implement `is_satisfied_by(candidate)`.
        - Build composite specifications using standard logical methods:
          `spec1.and_(spec2)`.
    """
    @abstractmethod
    def is_satisfied_by(self, candidate: T) -> bool:
        """Check if candidate satisfies the specification."""
        pass

    def and_(self, other: "Specification[T]") -> "AndSpecification[T]":
        return AndSpecification(self, other)

    def or_(self, other: "Specification[T]") -> "OrSpecification[T]":
        return OrSpecification(self, other)

    def not_(self) -> "NotSpecification[T]":
        return NotSpecification(self)

class AndSpecification[T](Specification[T]):
    """Composite specification representing logical AND."""
    def __init__(self, left: Specification[T], right: Specification[T]):
        self.left = left
        self.right = right

    def is_satisfied_by(self, candidate: T) -> bool:
        return (
            self.left.is_satisfied_by(candidate)
            and self.right.is_satisfied_by(candidate)
        )

class OrSpecification[T](Specification[T]):
    """Composite specification representing logical OR."""
    def __init__(self, left: Specification[T], right: Specification[T]):
        self.left = left
        self.right = right

    def is_satisfied_by(self, candidate: T) -> bool:
        return (
            self.left.is_satisfied_by(candidate)
            or self.right.is_satisfied_by(candidate)
        )

class NotSpecification[T](Specification[T]):
    """Composite specification representing logical NOT."""
    def __init__(self, spec: Specification[T]):
        self.spec = spec

    def is_satisfied_by(self, candidate: T) -> bool:
        return not self.spec.is_satisfied_by(candidate)
