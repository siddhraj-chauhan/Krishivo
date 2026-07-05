from abc import ABC, abstractmethod
from typing import Any


class ValueObject(ABC):
    """Base class for Domain Value Objects.

    Purpose:
        Represents a descriptive element of the domain with no conceptual
        identity of its own. Value Objects are defined entirely by the values
        of their attributes. Two Value Objects are structurally equal if all
        their components match.

    Responsibilities:
        - Maintain structural immutability (frozen behavior).
        - Enforce attribute-based equality (`__eq__`, `__hash__`).

    Usage Rules:
        - Inherit from this class and implement the abstract method
          `_equality_components()`.
        - All fields set during class initialization must be immutable
          (no setter modifications allowed).
        - Any modification of fields or deletion of attributes after
          assignment will raise an AttributeError.
    """
    def __setattr__(self, name: str, value: Any) -> None:
        if name in self.__dict__:
            raise AttributeError(
                "ValueObjects are immutable and attributes cannot be modified."
            )
        super().__setattr__(name, value)

    def __delattr__(self, name: str) -> None:
        if name in self.__dict__:
            raise AttributeError(
                "ValueObjects are immutable and attributes cannot be deleted."
            )
        super().__delattr__(name)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self._equality_components() == other._equality_components()

    def __hash__(self) -> int:
        return hash(self._equality_components())

    @abstractmethod
    def _equality_components(self) -> tuple[Any, ...]:
        """Subclasses must return tuple of attributes for structural equality."""
        pass
