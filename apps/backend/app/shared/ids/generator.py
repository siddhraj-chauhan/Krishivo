import uuid

from app.shared.interfaces.id_generator import IdentifierGenerator


class UuidIdentifierGenerator(IdentifierGenerator):
    """Concrete IdentifierGenerator implementing UUIDv4 string generation."""
    def generate(self) -> str:
        """Returns a string representation of a newly generated UUIDv4."""
        return str(uuid.uuid4())
