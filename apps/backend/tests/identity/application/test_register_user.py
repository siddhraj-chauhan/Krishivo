"""Unit tests for the RegisterUserCommandHandler."""

from unittest.mock import AsyncMock, Mock

import pytest

from app.modules.identity.application.commands.register_user import (
    RegisterUserCommand,
    RegisterUserCommandHandler,
)
from app.modules.identity.contracts.persistence import UserRepository
from app.modules.identity.contracts.security import PasswordHasher
from app.shared.interfaces.clock import Clock


@pytest.fixture
def mock_user_repo() -> AsyncMock:
    return AsyncMock(spec=UserRepository)


@pytest.fixture
def mock_password_hasher() -> Mock:
    hasher = Mock(spec=PasswordHasher)
    hasher.hash.return_value = "hashed_pw"
    return hasher


@pytest.fixture
def mock_clock() -> Mock:
    from datetime import UTC, datetime
    clock = Mock(spec=Clock)
    clock.now.return_value = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)
    return clock


async def test_register_user_success(
    mock_user_repo: AsyncMock, mock_password_hasher: Mock, mock_clock: Mock
) -> None:
    """Test successful user registration."""
    # Arrange
    handler = RegisterUserCommandHandler(
        user_repository=mock_user_repo,
        password_hasher=mock_password_hasher,
        clock=mock_clock,
    )
    command = RegisterUserCommand(
        email="newuser@example.com",
        raw_password="Password123!",
    )

    mock_user_repo.get_by_email.return_value = None  # Email not taken

    # Act
    result = await handler.handle(command)

    # 4. Assert
    assert result.is_success
    assert result.value is not None
    assert result.value.user_id is not None
    assert isinstance(result.value.user_id, str)
    assert result.value.email == "newuser@example.com"
    mock_user_repo.add.assert_called_once()
    mock_password_hasher.hash.assert_called_once_with("Password123!")


async def test_register_user_fails_when_email_exists(
    mock_user_repo: AsyncMock, mock_password_hasher: Mock, mock_clock: Mock
) -> None:
    """Test registration fails if email is already taken."""
    # Arrange
    handler = RegisterUserCommandHandler(
        user_repository=mock_user_repo,
        password_hasher=mock_password_hasher,
        clock=mock_clock,
    )
    command = RegisterUserCommand(
        email="existing@example.com",
        raw_password="Password123!",
    )

    mock_user_repo.get_by_email.return_value = Mock()  # Email taken

    # Act
    result = await handler.handle(command)

    # Assert
    assert result.is_success is False
    assert result.error == "User with this email already exists."
    mock_user_repo.add.assert_not_called()
