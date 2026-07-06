"""Register User Command."""

import uuid
from dataclasses import dataclass

from app.modules.identity.contracts.persistence import UserRepository
from app.modules.identity.contracts.security import PasswordHasher
from app.modules.identity.domain.aggregate import User
from app.modules.identity.domain.services.password_policy import PasswordPolicy
from app.modules.identity.domain.value_objects import (
    EmailAddress,
    PasswordHash,
    PhoneNumber,
)
from app.shared.cqrs.abstractions import Command, CommandResult
from app.shared.cqrs.handlers import CommandHandler
from app.shared.ddd.value_objects.user_id import UserId
from app.shared.interfaces.clock import Clock


@dataclass(frozen=True)
class RegisterUserCommand(Command["RegisterUserResult"]):
    """Command to register a new user."""

    email: str
    raw_password: str
    phone_number: str | None = None


@dataclass(frozen=True)
class RegisterUserResult:
    """Result of registering a new user."""

    user_id: str
    email: str


class RegisterUserCommandHandler(
    CommandHandler[RegisterUserCommand, CommandResult[RegisterUserResult]]
):
    """Handler for the RegisterUserCommand."""

    def __init__(
        self,
        user_repository: UserRepository,
        password_hasher: PasswordHasher,
        clock: Clock,
    ) -> None:
        self.user_repo = user_repository
        self.password_hasher = password_hasher
        self.clock = clock

    async def handle(
        self, command: RegisterUserCommand
    ) -> CommandResult[RegisterUserResult]:
        """Handles the user registration command."""
        # 1. Check if email already exists
        existing_user = await self.user_repo.get_by_email(command.email)
        if existing_user:
            return CommandResult.failure("User with this email already exists.")

        # 2. Enforce password policy
        try:
            PasswordPolicy.validate(command.raw_password)
        except ValueError as e:
            return CommandResult.failure(str(e))

        # 3. Create Value Objects
        try:
            email = EmailAddress(command.email)
            phone = PhoneNumber(command.phone_number) if command.phone_number else None
            user_id = UserId(str(uuid.uuid4()))
            hashed_password = PasswordHash(
                self.password_hasher.hash(command.raw_password)
            )
        except ValueError as e:
            return CommandResult.failure(str(e))

        # 4. Create User Aggregate
        user = User.register(
            id=user_id,
            email=email,
            password_hash=hashed_password,
            registered_at=self.clock.now(),
            phone_number=phone,
        )

        # 5. Persist
        await self.user_repo.add(user)

        # 6. Return Result
        return CommandResult.success(
            RegisterUserResult(
                user_id=str(user.id),
                email=str(user.email),
            )
        )
