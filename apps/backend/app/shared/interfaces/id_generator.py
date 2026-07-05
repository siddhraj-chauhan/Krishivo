"""Interfaces and protocols for unique ID generation."""

from typing import Protocol


class IdentifierStrategy(Protocol):
    """Protocol representing a strategy for generating unique identifier values."""

    def generate(self) -> str:
        """Generate a unique identifier value."""
        ...


class IdentifierGenerator(Protocol):
    """Interface for generating unique system identifiers.

    Subclasses can implement specific formats (UUID, ULID, KSUID, prefix-based IDs)
    without modifying the consumer's dependency structure.
    """
    def generate(self) -> str:
        """Generate a globally unique identifier string."""
        ...


class RequestIdGenerator(Protocol):
    """Protocol for generating a unique Request ID for request correlation."""

    def generate(self) -> str:
        """Generate a request identifier string."""
        ...


class CorrelationIdGenerator(Protocol):
    """Protocol for generating a unique Correlation ID for distributed tracing."""

    def generate(self) -> str:
        """Generate a correlation identifier string."""
        ...

