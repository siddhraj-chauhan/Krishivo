from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    """Interface for system clock providers.

    Decouples domain logic from concrete datetime retrieval to facilitate
    testability and time-mocking.
    """
    def now(self) -> datetime:
        """Return the current datetime, internally in UTC timezone."""
        ...
