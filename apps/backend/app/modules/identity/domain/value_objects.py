"""Value Objects for the Identity Domain."""

import re
import uuid
from dataclasses import dataclass
from typing import Any

from app.shared.ddd.value_object import ValueObject


@dataclass(frozen=True)
class RoleId(ValueObject):
    """Strongly typed wrapper for Role UUIDs."""
    value: uuid.UUID

    def _equality_components(self) -> tuple[Any, ...]:
        return (self.value,)

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class EmailAddress(ValueObject):
    """Value object encapsulating email address validation."""
    value: str

    def __post_init__(self) -> None:
        if not self.value or "@" not in self.value:
            raise ValueError("Invalid email address format.")

        # Super simple regex for domain validation, can be strengthened
        if not re.match(r"[^@]+@[^@]+\.[^@]+", self.value):
            raise ValueError("Invalid email address format.")

        # Ensure it's stored in a canonical format
        object.__setattr__(self, "value", self.value.lower().strip())

    def _equality_components(self) -> tuple[Any, ...]:
        return (self.value,)

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class PhoneNumber(ValueObject):
    """Value object encapsulating phone number validation."""
    value: str

    def __post_init__(self) -> None:
        # A real implementation would use something like python-phonenumbers
        # Here we just ensure it contains only digits and optional leading +
        clean_val = self.value.strip()
        if not re.match(r"^\+?[1-9]\d{1,14}$", clean_val):
            raise ValueError("Invalid phone number format.")

        object.__setattr__(self, "value", clean_val)

    def _equality_components(self) -> tuple[Any, ...]:
        return (self.value,)

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class PasswordHash(ValueObject):
    """Encapsulates a hashed password. NEVER stores raw passwords."""
    value: str

    def __post_init__(self) -> None:
        if not self.value:
            raise ValueError("Password hash cannot be empty.")

    def _equality_components(self) -> tuple[Any, ...]:
        return (self.value,)

    def __str__(self) -> str:
        return self.value
