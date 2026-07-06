"""JWT implementation of TokenProvider and RefreshTokenProvider contracts."""

import uuid
from datetime import timedelta
from typing import Any, cast

from jose import JWTError, jwt

from app.core.config import get_settings
from app.modules.identity.contracts.security import (
    AccessToken,
    RefreshToken,
    RefreshTokenProvider,
    TokenProvider,
)
from app.shared.interfaces.clock import Clock


class JwtTokenProvider(TokenProvider):
    """JWT implementation for access tokens."""

    def __init__(self, clock: Clock) -> None:
        self.settings = get_settings()
        self.clock = clock

    def generate_access_token(
        self, user_id: str, roles: list[str] | None = None, device_id: str | None = None
    ) -> AccessToken:
        """Generates an access token."""
        now = self.clock.now()
        duration = timedelta(minutes=self.settings.security.access_token_expire_minutes)
        expire = now + duration
        payload = {
            "iss": "krishivo-auth-service",
            "aud": "krishivo-api",
            "iat": now,
            "nbf": now,
            "exp": expire,
            "jti": str(uuid.uuid4()),
            "sub": user_id,
            "roles": roles or [],
            "tenant": None,
            "token_type": "access",
            "device_id": device_id,
        }
        token = jwt.encode(
            payload,
            self.settings.security.secret_key,
            algorithm=self.settings.security.algorithm,
        )
        return AccessToken(token=token, expires_at=expire)

    def validate_token(self, token: str) -> dict[str, Any]:
        """Validates an access token."""
        try:
            payload = jwt.decode(
                token,
                self.settings.security.secret_key,
                algorithms=[self.settings.security.algorithm],
            )
            if payload.get("token_type") != "access":
                raise ValueError("Invalid token type.")
            return cast(dict[str, Any], payload)
        except JWTError as e:
            raise ValueError(f"Invalid or expired token: {e}") from e


class JwtRefreshTokenProvider(RefreshTokenProvider):
    """JWT implementation for refresh tokens."""

    def __init__(self, clock: Clock) -> None:
        self.settings = get_settings()
        self.clock = clock

    def generate_refresh_token(
        self, user_id: str, device_id: str | None = None
    ) -> RefreshToken:
        """Generates a refresh token."""
        now = self.clock.now()
        duration = timedelta(days=self.settings.security.refresh_token_expire_days)
        expire = now + duration
        payload = {
            "iss": "krishivo-auth-service",
            "aud": "krishivo-api",
            "iat": now,
            "nbf": now,
            "exp": expire,
            "jti": str(uuid.uuid4()),
            "sub": user_id,
            "tenant": None,
            "token_type": "refresh",
            "device_id": device_id,
        }
        token = jwt.encode(
            payload,
            self.settings.security.secret_key,
            algorithm=self.settings.security.algorithm,
        )
        return RefreshToken(token=token, expires_at=expire)

    def validate_refresh_token(self, token: str) -> dict[str, Any]:
        """Validates a refresh token."""
        try:
            payload = jwt.decode(
                token,
                self.settings.security.secret_key,
                algorithms=[self.settings.security.algorithm],
            )
            if payload.get("type") != "refresh":
                raise ValueError("Invalid token type.")
            return cast(dict[str, Any], payload)
        except JWTError as e:
            raise ValueError(f"Invalid or expired refresh token: {e}") from e
