"""Core repository contract protocols.

Architectural Rule:
    Repositories must return pure Domain Entities rather than database ORM models.
    Infrastructure-level repository implementations are responsible for mapping
    between database-specific schemas (e.g. SQLAlchemy models) and pure domain
    aggregates/entities.
"""

from typing import Protocol

from app.shared.ddd.specification import Specification
from app.shared.persistence.pagination import PageRequest, PageResult


class ReadRepository[EntityT, ID](Protocol):
    """Standard read-only data access contract returning Domain Entities."""

    async def get_by_id(self, id: ID) -> EntityT | None:
        """Retrieves a single domain entity by its unique identifier.

        Args:
            id: The entity's primary identifier.

        Returns:
            The domain entity, or None if not found.
        """
        ...

    async def list(
        self,
        page_request: PageRequest,
        specification: Specification[EntityT] | None = None,
    ) -> PageResult[EntityT]:
        """Returns a paginated list of domain entities.

        Args:
            page_request: Contains paging options (page, size, offset).
            specification: Optional criteria to filter entities.

        Returns:
            A PageResult wrapper holding current page items and total counts.
        """
        ...

    async def exists(
        self,
        id: ID | None = None,
        specification: Specification[EntityT] | None = None,
    ) -> bool:
        """Determines if a domain entity with the specified identifier or spec exists.

        Args:
            id: The entity's primary identifier.
            specification: Optional criteria to filter entities.

        Returns:
            True if present, False otherwise.
        """
        ...

    async def count(self, specification: Specification[EntityT] | None = None) -> int:
        """Calculates total count of active domain entities.

        Args:
            specification: Optional criteria to filter entities.

        Returns:
            Total count of entities.
        """
        ...


class WriteRepository[EntityT, ID](Protocol):
    """Standard write-only data access contract for Domain Entities."""

    async def add(self, entity: EntityT) -> None:
        """Stages a new domain entity for persistence.

        Args:
            entity: The domain entity to insert.
        """
        ...

    async def update(self, entity: EntityT) -> None:
        """Stages modifications to an existing domain entity.

        Args:
            entity: The domain entity to update.
        """
        ...

    async def delete(self, entity: EntityT) -> None:
        """Stages a domain entity for deletion (soft or hard).

        Args:
            entity: The domain entity to delete.
        """
        ...

    async def delete_by_id(self, id: ID) -> None:
        """Stages a domain entity for deletion by ID without requiring a full load.

        Args:
            id: The entity's primary identifier.
        """
        ...

    async def restore(self, id: ID) -> None:
        """Restores a soft-deleted domain entity by its ID.

        Args:
            id: The entity's primary identifier.
        """
        ...


class Repository[EntityT, ID](
    ReadRepository[EntityT, ID], WriteRepository[EntityT, ID], Protocol
):
    """Unified read-write repository interface combining Read and Write contracts."""

    pass
