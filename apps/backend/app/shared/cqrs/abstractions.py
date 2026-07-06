"""CQRS Command and Query abstractions."""

from dataclasses import dataclass
from typing import Any

from app.shared.ddd.result import Result


@dataclass(frozen=True)
class Command[R]:
    """Base class for all commands.

    Commands encapsulate the intent to mutate state. They should be strictly
    validated (usually as Pydantic models in the real implementations).
    `R` is the expected result type, usually a CommandResult or specific DTO.
    """
    pass


@dataclass(frozen=True)
class Query[R]:
    """Base class for all queries.

    Queries encapsulate the intent to read state without mutating it.
    `R` is the expected result type, usually a QueryResult or specific DTO.
    """
    pass

class CommandResult[R](Result[R, str]):
    """Standardized response from a command handler using generic Result pattern."""

    @property
    def data(self) -> R | None:
        """Alias for .value for backward compatibility."""
        return self.value

    @classmethod
    def success(cls, data: R | None = None) -> "CommandResult[R]":
        return super().success(data) # type: ignore

    @classmethod
    def failure(cls, error: str) -> "CommandResult[Any]":
        return super().failure(error) # type: ignore

class QueryResult[R](Result[R, str]):
    """Standardized response from a query handler."""
    def __init__(self, data: R):
        super().__init__(is_success=True, value=data)

    @property
    def data(self) -> R:
        """Alias for .value for backward compatibility."""
        return self.value
