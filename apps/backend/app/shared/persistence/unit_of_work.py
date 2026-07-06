"""Unit of Work interface definition."""

from types import TracebackType
from typing import Protocol, Self


class UnitOfWork(Protocol):
    """Protocol coordinating transaction boundaries asynchronously."""

    async def __aenter__(self) -> Self:
        """Enters the transaction block context."""
        ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exits the transaction block context, performing rollback or commit."""
        ...

    async def commit(self) -> None:
        """Commits the active database transaction."""
        ...

    async def rollback(self) -> None:
        """Rolls back the active database transaction."""
        ...

    def is_active(self) -> bool:
        """Checks if a database transaction is currently active and usable."""
        ...

    def in_transaction(self) -> bool:
        """Checks if the unit of work context has an active transactional state."""
        ...
