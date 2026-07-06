"""Base database models and SQLAlchemy mixins."""

import uuid
from datetime import datetime
from typing import Any, ClassVar

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from app.infrastructure.database.naming import db_metadata
from app.shared.ddd.value_objects.user_id import UserId
from app.shared.ids.generator import Uuidv4IdentifierStrategy
from app.shared.interfaces.id_generator import IdentifierStrategy
from app.shared.utils.clock import SystemClock


# Custom SQLAlchemy type for UserId value object
class UserIdType(TypeDecorator[UserId]):
    """SQLAlchemy type decorator for UserId value object."""

    impl = String(100)
    cache_ok = True

    def process_bind_param(
        self, value: UserId | str | None, _dialect: Any
    ) -> str | None:
        if value is None:
            return None
        return str(value)

    def process_result_value(
        self, value: str | None, _dialect: Any
    ) -> UserId | None:
        if value is None:
            return None
        return UserId(value=value)


# Configurable global strategy for primary key ID generation
_id_strategy: IdentifierStrategy = Uuidv4IdentifierStrategy()


def set_db_id_strategy(strategy: IdentifierStrategy) -> None:
    """Updates the active IdentifierStrategy for database primary keys."""
    global _id_strategy
    _id_strategy = strategy


def generate_db_uuid() -> uuid.UUID:
    """Generates a UUID from the active IdentifierStrategy."""
    val = _id_strategy.generate()
    return uuid.UUID(val)


class Base(DeclarativeBase):
    """Base declarative class bound to naming convention metadata."""

    metadata = db_metadata


class TimestampMixin:
    """Mixin adding created_at and updated_at tracking fields."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: SystemClock().now(),
        nullable=False,
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=lambda: SystemClock().now(),
        onupdate=lambda: SystemClock().now(),
        nullable=True,
    )


class AuditMixin:
    """Mixin adding created_by and updated_by field tracking."""

    created_by: Mapped[UserId | None] = mapped_column(UserIdType, nullable=True)
    updated_by: Mapped[UserId | None] = mapped_column(UserIdType, nullable=True)


class SoftDeleteMixin:
    """Mixin adding soft-delete deleted_at and deleted_by flags."""

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    deleted_by: Mapped[UserId | None] = mapped_column(
        UserIdType, nullable=True, default=None
    )

    @property
    def is_deleted(self) -> bool:
        """Helper checking if the record is currently soft-deleted."""
        return self.deleted_at is not None

    def delete(self, by: UserId | None = None) -> None:
        """Flags the record as soft-deleted."""
        self.deleted_at = SystemClock().now()
        self.deleted_by = by

    def restore(self) -> None:
        """Restores a soft-deleted record back to active state."""
        self.deleted_at = None
        self.deleted_by = None


class OptimisticLockMixin:
    """Mixin enabling automatic optimistic concurrency version checks."""

    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    __mapper_args__: ClassVar[dict[str, Any]] = {
        "version_id_col": version,
    }


class BaseModel(Base, TimestampMixin, SoftDeleteMixin, OptimisticLockMixin, AuditMixin):
    """Abstract model class providing standard PK, timestamps, soft-delete, audit,
    and versioning.
    """

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=generate_db_uuid,
    )
