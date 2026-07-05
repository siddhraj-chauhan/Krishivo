from typing import Protocol

class IdentifierGenerator(Protocol):
    """Interface for generating unique system identifiers.
    
    Subclasses can implement specific formats (UUID, ULID, KSUID, prefix-based IDs)
    without modifying the consumer's dependency structure.
    """
    def generate(self) -> str:
        """Generate a globally unique identifier string."""
        ...
