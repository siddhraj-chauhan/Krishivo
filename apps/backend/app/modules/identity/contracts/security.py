"""Security contracts for the Identity Module."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol


@dataclass(frozen=True)
class AccessToken:
    token: str
    expires_at: datetime

@dataclass(frozen=True)
class RefreshToken:
    token: str
    expires_at: datetime


class PasswordHasher(Protocol):
    """Contract for hashing and verifying passwords."""

    def hash(self, raw_password: str) -> str:
        """Hashes a raw password."""
        ...

    def verify(self, raw_password: str, hashed_password: str) -> bool:
        """Verifies a raw password against a hashed password."""
        ...


class TokenProvider(Protocol):
    """Contract for generating and validating access tokens."""

    def generate_access_token(
        self, user_id: str, roles: list[str] | None = None, device_id: str | None = None
    ) -> AccessToken:
        """Generates an access token for a subject."""
        ...

    def validate_token(self, token: str) -> dict[str, Any]:
        """Validates an access token and returns its payload claims.

        Raises:
            ValueError: If the token is invalid or expired.
        """
        ...


class RefreshTokenProvider(Protocol):
    """Contract for generating and validating refresh tokens."""

    def generate_refresh_token(
        self, user_id: str, device_id: str | None = None
    ) -> RefreshToken:
        """Generates a secure refresh token for a subject."""
        ...

    def validate_refresh_token(self, token: str) -> dict[str, Any]:
        """Validates a refresh token and returns its payload claims.

        Raises:
            ValueError: If the token is invalid or expired.
        """
        ...

class RefreshTokenRepository(Protocol):
    """Contract for storing/revoking refresh tokens for stateless auth."""

    async def save(self, token_data: Any) -> None:
        """Saves a refresh token to the repository."""
        ...

    async def revoke(self, token_id: str) -> None:
        """Revokes a refresh token, making it unusable."""
        ...

    async def is_revoked(self, token_id: str) -> bool:
        """Checks if a refresh token has been revoked."""
        ...
