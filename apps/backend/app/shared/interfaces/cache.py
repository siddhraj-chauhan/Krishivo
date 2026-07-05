from typing import Any, Protocol


class Cache(Protocol):
    async def get(self, key: str) -> Any | None:
        """Retrieve a value from the cache."""
        ...

    async def set(
        self, key: str, value: Any, expire_seconds: int | None = None
    ) -> None:
        """Store a value in the cache with optional TTL."""
        ...

    async def delete(self, key: str) -> None:
        """Delete a key from the cache."""
        ...
