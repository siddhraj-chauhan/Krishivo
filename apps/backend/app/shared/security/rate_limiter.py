"""Concrete RateLimiter implementations for in-memory and development environments."""

import time

from app.shared.interfaces.rate_limiter import (
    RateLimiter,
    RateLimitKey,
    RateLimitPolicy,
)


class NoOpRateLimiter(RateLimiter):
    """Bypasses all rate limiting constraints (useful for testing)."""

    async def is_rate_limited(
        self, _key: str | RateLimitKey, _policy: RateLimitPolicy
    ) -> bool:
        return False


class InMemoryRateLimiter(RateLimiter):
    """Local, in-memory rate limiter using sliding window request history."""

    def __init__(self) -> None:
        # Maps key -> list of float timestamps
        self._requests: dict[str, list[float]] = {}

    async def is_rate_limited(
        self, key: str | RateLimitKey, policy: RateLimitPolicy
    ) -> bool:
        str_key = key.value if isinstance(key, RateLimitKey) else key
        now = time.time()
        cutoff = now - policy.period_seconds

        # Get existing timestamps and filter out older ones
        timestamps = self._requests.get(str_key, [])
        filtered_timestamps = [t for t in timestamps if t > cutoff]

        if len(filtered_timestamps) >= policy.limit:
            self._requests[str_key] = filtered_timestamps
            return True

        filtered_timestamps.append(now)
        self._requests[str_key] = filtered_timestamps
        return False
