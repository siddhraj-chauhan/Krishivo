"""Rate Limiting Abstraction Interfaces."""

from dataclasses import dataclass
from typing import Protocol

from starlette.types import Scope


@dataclass(frozen=True, slots=True)
class RateLimitKey:
    """Encapsulates the unique identifier used for tracking rate limit budgets."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class RateLimitPolicy:
    """Configures the rate limit boundaries (requests per window)."""

    limit: int
    period_seconds: int


class RateLimitIdentityResolver(Protocol):
    """Protocol for resolving rate limiting identity from an ASGI Scope."""

    async def resolve_identity(self, scope: Scope) -> RateLimitKey:
        """Resolve a unique identity key from the request scope."""
        ...


class RateLimiter(Protocol):
    """Protocol for checking and tracking client request frequencies."""

    async def is_rate_limited(
        self, key: str | RateLimitKey, policy: RateLimitPolicy
    ) -> bool:
        """Determines if the key has exceeded the rate limit policy constraints.

        Args:
            key: Uniquely identifies the client (e.g., IP address, API key, user ID).
            policy: The configured rate limit constraint (limit, period).

        Returns:
            True if the rate limit is exceeded, False otherwise.
        """
        ...
