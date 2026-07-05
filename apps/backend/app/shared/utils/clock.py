from datetime import datetime, timezone
from app.shared.interfaces.clock import Clock

class SystemClock(Clock):
    """Concrete clock implementation using python system datetime in UTC."""
    def now(self) -> datetime:
        """Returns the current timezone-aware UTC datetime."""
        return datetime.now(timezone.utc)
