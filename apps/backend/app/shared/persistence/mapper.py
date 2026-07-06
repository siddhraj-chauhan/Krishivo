"""Domain-ORM translation mapper protocols."""

from typing import Protocol


class Mapper[DomainT, OrmT](Protocol):
    """Scaffold interface for mapping between Domain Entities and ORM models."""

    def to_domain(self, orm: OrmT) -> DomainT:
        """Converts an ORM model instance into a pure Domain Entity."""
        ...

    def to_orm(self, domain: DomainT) -> OrmT:
        """Converts a pure Domain Entity into an ORM model instance."""
        ...
