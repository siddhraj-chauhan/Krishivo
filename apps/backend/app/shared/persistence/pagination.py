"""Pagination request and result structures."""

from dataclasses import dataclass, field
from math import ceil


@dataclass(frozen=True, slots=True)
class PageRequest:
    """Encapsulates pagination parameters for query requests."""

    page: int = field(default=1)
    size: int = field(default=20)
    sort_by: str | None = field(default=None)
    sort_direction: str | None = field(default=None)
    include_deleted: bool = field(default=False)

    def __post_init__(self) -> None:
        if self.page < 1:
            raise ValueError("Page index must be 1 or greater.")
        if self.size < 1:
            raise ValueError("Page size must be 1 or greater.")
        if self.size > 100:
            # Enforce guardrails on max page size
            object.__setattr__(self, "size", 100)

    @property
    def offset(self) -> int:
        """Calculates SQL query row offset."""
        return (self.page - 1) * self.size


@dataclass(frozen=True, slots=True)
class PageResult[T]:
    """Contains standard paginated query outputs."""

    items: list[T]
    total: int
    page: int
    size: int

    @property
    def total_pages(self) -> int:
        """Calculates total number of pages."""
        if self.size == 0:
            return 0
        return ceil(self.total / self.size)

    @property
    def has_next(self) -> bool:
        """Indicates if subsequent pages exist."""
        return self.page < self.total_pages

    @property
    def has_previous(self) -> bool:
        """Indicates if prior pages exist."""
        return self.page > 1
