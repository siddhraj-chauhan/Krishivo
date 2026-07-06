"""Bcrypt implementation of the PasswordHasher contract."""

from passlib.context import CryptContext

from app.modules.identity.contracts.security import PasswordHasher


class BcryptPasswordHasher(PasswordHasher):
    """Password hasher using Bcrypt."""

    def __init__(self) -> None:
        self._pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    def hash(self, raw_password: str) -> str:
        """Hashes a raw password."""
        from typing import cast
        return cast(str, self._pwd_context.hash(raw_password))

    def verify(self, raw_password: str, hashed_password: str) -> bool:
        """Verifies a raw password against a hashed password."""
        from typing import cast
        return cast(bool, self._pwd_context.verify(raw_password, hashed_password))
