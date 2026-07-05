from typing import Any, Protocol


class Logger(Protocol):
    def info(self, msg: str, *args: Any, **kwargs: Any) -> None:
        """Log an informational message."""
        ...

    def error(self, msg: str, *args: Any, **kwargs: Any) -> None:
        """Log an error message."""
        ...

    def warning(self, msg: str, *args: Any, **kwargs: Any) -> None:
        """Log a warning message."""
        ...

    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None:
        """Log a debug message."""
        ...
