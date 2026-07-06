"""Persistence contracts for the Identity Module."""

from typing import Protocol

from app.modules.identity.domain.aggregate import User
from app.shared.ddd.value_objects.user_id import UserId
from app.shared.persistence.repository import Repository


class UserRepository(Repository[User, UserId], Protocol):
    """Contract for User persistence operations."""

    async def get_by_email(self, email: str) -> User | None:
        """Retrieves a user by their exact email address."""
        ...
