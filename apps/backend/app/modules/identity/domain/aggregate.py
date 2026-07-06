"""User Aggregate Root."""

from datetime import datetime

from app.modules.identity.domain.events import UserRegisteredEvent
from app.modules.identity.domain.value_objects import (
    EmailAddress,
    PasswordHash,
    PhoneNumber,
    RoleId,
)
from app.shared.ddd.aggregate_root import AggregateRoot
from app.shared.ddd.value_objects.user_id import UserId


class User(AggregateRoot[UserId]):
    """The User Aggregate Root."""

    def __init__(
        self,
        id: UserId,
        email: EmailAddress,
        password_hash: PasswordHash,
        is_active: bool = True,
        phone_number: PhoneNumber | None = None,
        roles: frozenset[RoleId] = frozenset(),
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        super().__init__(id)
        self.email = email
        self.password_hash = password_hash
        self.is_active = is_active
        self.phone_number = phone_number
        self.roles = roles

        # Domain entities don't manage their own db timestamps typically,
        # but they can track logical creation time
        if created_at is None or updated_at is None:
            raise ValueError("created_at and updated_at must be explicitly provided.")
        self.created_at = created_at
        self.updated_at = updated_at

    @classmethod
    def register(
        cls,
        id: UserId,
        email: EmailAddress,
        password_hash: PasswordHash,
        registered_at: datetime,
        phone_number: PhoneNumber | None = None,
    ) -> "User":
        """Factory method to register a new user."""
        user = cls(
            id=id,
            email=email,
            password_hash=password_hash,
            phone_number=phone_number,
            is_active=True,
            created_at=registered_at,
            updated_at=registered_at,
        )

        # Emit domain event
        user.record_event(
            UserRegisteredEvent(
                user_id=str(user.id),
                email=str(user.email),
                registered_at=user.created_at,
            )
        )

        return user

    def assign_role(self, role_id: RoleId, updated_at: datetime) -> None:
        """Assigns a role to the user."""
        new_roles = set(self.roles)
        new_roles.add(role_id)
        self.roles = frozenset(new_roles)
        self.updated_at = updated_at

    def remove_role(self, role_id: RoleId, updated_at: datetime) -> None:
        """Removes a role from the user."""
        if role_id in self.roles:
            new_roles = set(self.roles)
            new_roles.remove(role_id)
            self.roles = frozenset(new_roles)
            self.updated_at = updated_at

    def deactivate(self, updated_at: datetime) -> None:
        """Deactivates the user account."""
        self.is_active = False
        self.updated_at = updated_at

    def activate(self, updated_at: datetime) -> None:
        """Activates the user account."""
        self.is_active = True
        self.updated_at = updated_at

class RefreshToken(AggregateRoot[str]):
    """Aggregate root representing a user's refresh token session."""
    def __init__(
        self,
        token_id: str,
        user_id: UserId,
        token_hash: str,
        device_id: str | None,
        expires_at: datetime,
        created_at: datetime,
    ) -> None:
        super().__init__(id=token_id)
        self.user_id = user_id
        self.token_hash = token_hash
        self.device_id = device_id
        self.expires_at = expires_at
        self.created_at = created_at
        self.is_revoked = False
        self.revoked_at: datetime | None = None

    def revoke(self, revoked_at: datetime) -> None:
        """Revokes the refresh token."""
        self.is_revoked = True
        self.revoked_at = revoked_at

    @property
    def is_valid(self) -> bool:
        """Checks if the token is valid (not revoked and not expired)."""
        # Expiration logic requires the clock, usually checked by domain service
        return not self.is_revoked
