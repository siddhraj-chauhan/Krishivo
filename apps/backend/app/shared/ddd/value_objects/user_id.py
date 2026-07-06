"""User ID value object."""

from dataclasses import dataclass
from typing import Any

from app.shared.ddd.value_object import ValueObject


@dataclass(frozen=True, slots=True)
class UserId(ValueObject):
    """Domain representation of a user identity."""
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("UserId value cannot be empty")

    def _equality_components(self) -> tuple[Any, ...]:
        return (self.value,)

    def __str__(self) -> str:
        return self.value
