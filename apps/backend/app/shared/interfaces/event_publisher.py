from typing import Any, Protocol


class EventPublisher(Protocol):
    async def publish(self, event: Any) -> None:
        """Publish a domain event to subscribers/event brokers."""
        ...
