"""Concrete implementations of ID generators."""

import uuid

from app.shared.interfaces.id_generator import (
    CorrelationIdGenerator,
    IdentifierGenerator,
    IdentifierStrategy,
    RequestIdGenerator,
)


class Uuidv4IdentifierStrategy(IdentifierStrategy):
    """Strategy for generating UUIDv4 identifiers."""

    def generate(self) -> str:
        return str(uuid.uuid4())


class UuidIdentifierGenerator(IdentifierGenerator):
    """Concrete IdentifierGenerator implementing UUIDv4 string generation."""

    def __init__(self, strategy: IdentifierStrategy | None = None) -> None:
        self.strategy = strategy or Uuidv4IdentifierStrategy()

    def generate(self) -> str:
        """Returns a string representation of a newly generated UUIDv4."""
        return self.strategy.generate()


class UuidRequestIdGenerator(RequestIdGenerator):
    """Concrete RequestIdGenerator implementing UUIDv4 string generation."""

    def __init__(self, strategy: IdentifierStrategy | None = None) -> None:
        self.strategy = strategy or Uuidv4IdentifierStrategy()

    def generate(self) -> str:
        return self.strategy.generate()


class UuidCorrelationIdGenerator(CorrelationIdGenerator):
    """Concrete CorrelationIdGenerator implementing UUIDv4 string generation."""

    def __init__(self, strategy: IdentifierStrategy | None = None) -> None:
        self.strategy = strategy or Uuidv4IdentifierStrategy()

    def generate(self) -> str:
        return self.strategy.generate()

