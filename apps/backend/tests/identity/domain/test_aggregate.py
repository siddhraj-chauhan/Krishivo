"""Unit tests for the User Aggregate."""

import uuid
from datetime import UTC, datetime

from app.modules.identity.domain.aggregate import User
from app.modules.identity.domain.events import UserRegisteredEvent
from app.modules.identity.domain.value_objects import (
    EmailAddress,
    PasswordHash,
    PhoneNumber,
)
from app.shared.ddd.value_objects.user_id import UserId


def test_user_registration_creates_valid_aggregate_and_event() -> None:
    """Test that registering a user sets correct fields and raises the domain event."""
    user_id = UserId(str(uuid.uuid4()))
    email = EmailAddress("test@example.com")
    password_hash = PasswordHash("hashed_secret")
    phone = PhoneNumber("+1234567890")

    # Act
    user = User.register(
        id=user_id,
        email=email,
        password_hash=password_hash,
        phone_number=phone,
        registered_at=datetime.now(UTC),
    )

    # Assert Fields
    assert user.id == user_id
    assert user.email.value == "test@example.com"
    assert user.password_hash.value == "hashed_secret"
    assert user.phone_number is not None
    assert user.phone_number.value == "+1234567890"
    assert user.is_active is True

    # Assert Domain Event
    events = user.domain_events
    assert len(events) == 1
    event = events[0]
    assert isinstance(event, UserRegisteredEvent)
    assert event.user_id == str(user_id)
    assert event.email == "test@example.com"
