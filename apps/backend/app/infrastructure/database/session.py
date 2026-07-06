"""Database session manager and dependencies."""

import logging
from collections.abc import AsyncGenerator
from typing import Any

from fastapi import Depends
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import AppSettings
from app.infrastructure.database.transaction import SqlAlchemyUnitOfWork
from app.shared.persistence.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


class DatabaseSessionManager:
    """Manages the lifecycle of the SQLAlchemy AsyncEngine and session makers."""

    def __init__(self) -> None:
        self._engine: AsyncEngine | None = None
        self._sessionmaker: async_sessionmaker[AsyncSession] | None = None

    def initialize(self, settings: AppSettings) -> None:
        """Initializes the async engine and sessionmaker from settings.

        Args:
            settings: Loaded application configuration.
        """
        if self._engine is not None:
            logger.warning("DatabaseSessionManager is already initialized.")
            return

        connect_args: dict[str, Any] = {}
        if settings.db.statement_timeout is not None:
            # command_timeout parameter for asyncpg is specified in seconds
            connect_args["command_timeout"] = settings.db.statement_timeout / 1000.0

        logger.info(
            f"Initializing database engine connected to "
            f"{settings.db.host}:{settings.db.port}"
        )

        self._engine = create_async_engine(
            settings.db.url,
            pool_size=settings.db.pool_size,
            max_overflow=settings.db.max_overflow,
            pool_timeout=settings.db.pool_timeout,
            pool_recycle=settings.db.pool_recycle,
            pool_pre_ping=settings.db.pool_pre_ping,
            isolation_level=settings.db.isolation_level,
            echo=settings.db.echo_sql,
            connect_args=connect_args,
        )

        self._sessionmaker = async_sessionmaker(
            bind=self._engine,
            expire_on_commit=False,
            class_=AsyncSession,
        )

    async def close(self) -> None:
        """Disposes of the async engine and releases connections."""
        if self._engine is None:
            logger.warning("DatabaseSessionManager close called but not initialized.")
            return

        logger.info("Closing database engine pool connections...")
        await self._engine.dispose()
        self._engine = None
        self._sessionmaker = None

    @property
    def engine(self) -> AsyncEngine:
        """Returns the active AsyncEngine instance."""
        if self._engine is None:
            raise RuntimeError("DatabaseSessionManager is not initialized.")
        return self._engine

    @property
    def sessionmaker(self) -> async_sessionmaker[AsyncSession]:
        """Returns the active async_sessionmaker instance."""
        if self._sessionmaker is None:
            raise RuntimeError("DatabaseSessionManager is not initialized.")
        return self._sessionmaker

    def is_initialized(self) -> bool:
        """Checks if the session manager has been initialized."""
        return self._engine is not None and self._sessionmaker is not None

    async def dispose(self) -> None:
        """Alias for close(), gracefully disposes of the async engine."""
        await self.close()

    async def health_diagnostics(self) -> dict[str, Any]:
        """Returns diagnostics about the connection pool."""
        if self._engine is None:
            return {"status": "uninitialized"}

        # Asyncpg pool metrics are available via SQLAlchemy pool statistics
        pool = self._engine.pool
        return {
            "size": getattr(pool, "size", lambda: 0)(),
            "checkedin": getattr(pool, "checkedin", lambda: 0)(),
            "checkedout": getattr(pool, "checkedout", lambda: 0)(),
            "overflow": getattr(pool, "overflow", lambda: 0)(),
        }

    def get_session(self) -> AsyncSession:
        """Creates and returns a new AsyncSession."""
        if self._sessionmaker is None:
            raise RuntimeError("DatabaseSessionManager is not initialized.")
        return self._sessionmaker()


# Global Singleton Manager
session_manager = DatabaseSessionManager()


async def get_db_session() -> AsyncGenerator[AsyncSession]:
    """FastAPI dependency yielding a new database session.

    Cleans up the session after the request finishes.
    """
    session = session_manager.get_session()
    try:
        yield session
    finally:
        await session.close()


async def get_unit_of_work(
    session: AsyncSession = Depends(get_db_session),  # noqa: B008
) -> AsyncGenerator[UnitOfWork]:
    """FastAPI dependency yielding a UnitOfWork.

    Enforces UoW transaction boundaries for downstream components.
    """
    uow = SqlAlchemyUnitOfWork(session)
    yield uow
