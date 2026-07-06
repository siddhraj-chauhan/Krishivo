"""SQLAlchemy Unit of Work implementation."""

import logging
from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, AsyncSessionTransaction

from app.infrastructure.database.exceptions import translate_db_exception
from app.shared.events.event_bus import EventBus
from app.shared.persistence.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


class SqlAlchemyUnitOfWork(UnitOfWork):
    """SQLAlchemy implementation of the UnitOfWork protocol.

    Manages AsyncSession transaction boundaries, supporting nested transactions,
    and coordinates domain event publishing prior to commit.
    """

    def __init__(
        self, session: AsyncSession, event_bus: EventBus | None = None
    ) -> None:
        self.session = session
        self._transaction: AsyncSessionTransaction | None = None
        self._event_bus = event_bus

    async def __aenter__(self) -> Self:
        try:
            if self.session.in_transaction():
                # Start nested transaction (SAVEPOINT) if a transaction
                # is already active
                self._transaction = await self.session.begin_nested()
            else:
                self._transaction = await self.session.begin()
            return self
        except Exception as e:
            raise translate_db_exception(e) from e

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        try:
            if exc_type is not None:
                await self.rollback()
            else:
                await self.commit()
        except Exception as e:
            raise translate_db_exception(e) from e

    async def _publish_domain_events(self) -> None:
        if not self._event_bus:
            return
        aggregates = self.session.info.get("aggregates", set())
        for aggregate in aggregates:
            events = aggregate.domain_events
            if events:
                await self._event_bus.publish_many(list(events))
                aggregate.clear_events()
        # Ensure we clear the tracked aggregates so they don't get processed again
        self.session.info["aggregates"] = set()

    async def commit(self) -> None:
        try:
            if self._transaction:
                await self.session.commit()
                # Strictly publish after a successful commit
                await self._publish_domain_events()
        except Exception as e:
            raise translate_db_exception(e) from e

    async def rollback(self) -> None:
        try:
            if self._transaction:
                await self.session.rollback()
        except Exception as e:
            raise translate_db_exception(e) from e

    def is_active(self) -> bool:
        """Determines if the underlying session connection is active."""
        return bool(self.session.is_active)

    def in_transaction(self) -> bool:
        """Determines if session runs inside a transaction block."""
        return self.session.in_transaction()
