"""Authentication context for currently authenticated users."""

import contextvars
import uuid
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class AuthenticationContext:
    """Represents the context of an authenticated identity making a request."""
    user_id: uuid.UUID
    roles: frozenset[str] = frozenset()
    metadata: dict[str, Any] | None = None

    def has_role(self, role: str) -> bool:
        """Checks if the user has a specific role."""
        return role in self.roles

    @property
    def is_authenticated(self) -> bool:
        """Convenience property for checking authentication state.
        If an instance of AuthenticationContext exists, it implies authenticated."""
        return True

# The underlying ContextVar, kept private from the rest of the application
_auth_context_var: contextvars.ContextVar[AuthenticationContext] = (
    contextvars.ContextVar("auth_context")
)

def set_authentication_context(
    context: AuthenticationContext,
) -> contextvars.Token[AuthenticationContext]:
    """Sets the authentication context for the current execution flow."""
    return _auth_context_var.set(context)

def clear_authentication_context(
    token: contextvars.Token[AuthenticationContext],
) -> None:
    """Restores the previous authentication context."""
    _auth_context_var.reset(token)

class AuthenticationContextProvider(Protocol):
    """Abstract provider to securely fetch the current AuthenticationContext."""

    def get_context(self) -> AuthenticationContext:
        """Retrieves the active authentication context.

        Raises:
            ValueError: If no authenticated context is active.
        """
        ...

class ContextVarAuthenticationContextProvider(AuthenticationContextProvider):
    """Concrete provider utilizing Python's native ContextVars."""

    def get_context(self) -> AuthenticationContext:
        try:
            return _auth_context_var.get()
        except LookupError as e:
            raise ValueError("No active authentication context found.") from e
