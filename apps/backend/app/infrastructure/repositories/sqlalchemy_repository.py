"""Base SQLAlchemy Repository implementation."""

import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.exceptions import translate_db_exception
from app.shared.ddd.aggregate_root import AggregateRoot
from app.shared.ddd.specification import Specification
from app.shared.persistence.mapper import Mapper
from app.shared.persistence.pagination import PageRequest, PageResult
from app.shared.persistence.repository import Repository

logger = logging.getLogger(__name__)

class SqlAlchemyRepository[DomainT, OrmT, ID](Repository[DomainT, ID]):
    """Generic repository implementation for SQLAlchemy 2.0 with async support.

    Maps internally to Domain Entities using the provided Mapper abstraction.
    """

    def __init__(
        self,
        session: AsyncSession,
        model_class: type[OrmT],
        mapper: Mapper[DomainT, OrmT],
    ) -> None:
        self.session = session
        self.model_class = model_class
        self.mapper = mapper

    def _is_soft_delete_model(self) -> bool:
        """Determines if the ORM model supports soft deletion."""
        return hasattr(self.model_class, "deleted_at")

    def _track_aggregate(self, entity: DomainT) -> None:
        """Tracks the aggregate in the session so the UnitOfWork can extract events."""
        if isinstance(entity, AggregateRoot):
            if "aggregates" not in self.session.info:
                self.session.info["aggregates"] = set()
            self.session.info["aggregates"].add(entity)

    async def get_by_id(self, id: ID) -> DomainT | None:
        try:
            stmt = select(self.model_class).where(self.model_class.id == id)  # type: ignore[attr-defined]
            if self._is_soft_delete_model():
                stmt = stmt.where(self.model_class.deleted_at.is_(None))  # type: ignore[attr-defined]

            result = await self.session.execute(stmt)
            orm_obj = result.scalar_one_or_none()
            if orm_obj is None:
                return None
            return self.mapper.to_domain(orm_obj)
        except Exception as e:
            raise translate_db_exception(e) from e

    async def list(
        self,
        page_request: PageRequest,
        specification: Specification[DomainT] | None = None,
    ) -> PageResult[DomainT]:
        if specification is not None:
            raise NotImplementedError("Specification support is not yet implemented.")
        try:
            # Count total active records
            count_stmt = select(func.count()).select_from(self.model_class)
            if self._is_soft_delete_model():
                count_stmt = count_stmt.where(self.model_class.deleted_at.is_(None))  # type: ignore[attr-defined]

            total_result = await self.session.execute(count_stmt)
            total = total_result.scalar_one()

            # Retrieve active records for page
            stmt = select(self.model_class)
            if self._is_soft_delete_model():
                stmt = stmt.where(self.model_class.deleted_at.is_(None))  # type: ignore[attr-defined]

            stmt = stmt.offset(page_request.offset).limit(page_request.size)
            result = await self.session.execute(stmt)
            orm_items = result.scalars().all()

            domain_items = [self.mapper.to_domain(item) for item in orm_items]
            return PageResult(
                items=domain_items,
                total=total,
                page=page_request.page,
                size=page_request.size,
            )
        except Exception as e:
            raise translate_db_exception(e) from e

    async def exists(
        self,
        id: ID | None = None,
        specification: Specification[DomainT] | None = None,
    ) -> bool:
        if specification is not None:
            raise NotImplementedError("Specification support is not yet implemented.")
        if id is None:
            raise ValueError("An ID must be provided to check existence.")

        try:
            stmt = select(1).where(self.model_class.id == id)  # type: ignore[attr-defined]
            if self._is_soft_delete_model():
                stmt = stmt.where(self.model_class.deleted_at.is_(None))  # type: ignore[attr-defined]

            result = await self.session.execute(stmt)
            return result.scalar() is not None
        except Exception as e:
            raise translate_db_exception(e) from e

    async def count(self, specification: Specification[DomainT] | None = None) -> int:
        if specification is not None:
            raise NotImplementedError("Specification support is not yet implemented.")
        try:
            stmt = select(func.count()).select_from(self.model_class)
            if self._is_soft_delete_model():
                stmt = stmt.where(self.model_class.deleted_at.is_(None))  # type: ignore[attr-defined]

            result = await self.session.execute(stmt)
            return result.scalar_one()
        except Exception as e:
            raise translate_db_exception(e) from e

    async def add(self, entity: DomainT) -> None:
        try:
            orm_obj = self.mapper.to_orm(entity)
            self.session.add(orm_obj)
        except Exception as e:
            raise translate_db_exception(e) from e
        else:
            self._track_aggregate(entity)

    async def update(self, entity: DomainT) -> None:
        try:
            orm_obj = self.mapper.to_orm(entity)
            await self.session.merge(orm_obj)
        except Exception as e:
            raise translate_db_exception(e) from e
        else:
            self._track_aggregate(entity)

    async def delete(self, entity: DomainT) -> None:
        try:
            # Look up existing record to perform deletion on attached instance
            entity_id = getattr(entity, "id", None)
            if entity_id is None:
                raise ValueError("Cannot delete entity without a valid identity ID.")

            await self.delete_by_id(entity_id)
        except Exception as e:
            raise translate_db_exception(e) from e
        else:
            self._track_aggregate(entity)

    async def delete_by_id(self, id: ID) -> None:
        try:
            stmt = select(self.model_class).where(self.model_class.id == id)  # type: ignore[attr-defined]
            result = await self.session.execute(stmt)
            orm_obj = result.scalar_one_or_none()

            if orm_obj is None:
                return

            if self._is_soft_delete_model():
                # Perform soft delete using mixin delete method
                if hasattr(orm_obj, "delete"):
                    orm_obj.delete()
                    await self.session.merge(orm_obj)
            else:
                # Perform hard delete
                await self.session.delete(orm_obj)
        except Exception as e:
            raise translate_db_exception(e) from e

    async def restore(self, id: ID) -> None:
        try:
            if not self._is_soft_delete_model():
                raise ValueError("Restore is only supported on soft-delete models.")

            stmt = select(self.model_class).where(self.model_class.id == id)  # type: ignore[attr-defined]
            result = await self.session.execute(stmt)
            orm_obj = result.scalar_one_or_none()

            if orm_obj is not None and hasattr(orm_obj, "restore"):
                orm_obj.restore()
                await self.session.merge(orm_obj)
        except Exception as e:
            raise translate_db_exception(e) from e
