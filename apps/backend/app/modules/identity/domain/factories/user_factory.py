"""User Factory implementation."""

from app.modules.identity.domain.aggregate import User
from app.modules.identity.domain.value_objects import (
    EmailAddress,
    PasswordHash,
    PhoneNumber,
)
from app.shared.ddd.value_objects.user_id import UserId
from app.shared.interfaces.clock import Clock


class UserFactory:
    """Concrete factory for creating User aggregates."""

    def __init__(self, clock: Clock) -> None:
        self.clock = clock

    def create_new_user(
        self,
        id: UserId,
        email: EmailAddress,
        password_hash: PasswordHash,
        phone_number: PhoneNumber | None = None,
    ) -> User:
        """Creates a new User aggregate with properly injected timestamps."""
        registered_at = self.clock.now()

        return User.register(
            id=id,
            email=email,
            password_hash=password_hash,
            registered_at=registered_at,
            phone_number=phone_number,
        )
