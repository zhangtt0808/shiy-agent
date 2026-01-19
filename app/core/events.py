"""Event bus for memory update notifications."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any

from app.core.logger import get_logger

logger = get_logger("shiy.core.events")


class MemoryUpdateEvent:
    """Memory update event data."""

    def __init__(self, user_id: uuid.UUID, count: int) -> None:
        """Initialize memory update event."""
        self.user_id = user_id
        self.count = count

    def to_sse_data(self) -> str:
        """Convert to SSE data format."""
        return json.dumps({"user_id": str(self.user_id), "count": self.count})


class EventBus:
    """Simple event bus using asyncio.Queue for memory update notifications."""

    def __init__(self) -> None:
        """Initialize event bus with per-user queues."""
        # Map user_id -> asyncio.Queue
        self._queues: dict[uuid.UUID, asyncio.Queue[MemoryUpdateEvent]] = {}
        self._lock = asyncio.Lock()

    async def subscribe(self, user_id: uuid.UUID) -> asyncio.Queue[MemoryUpdateEvent]:
        """Subscribe to events for a user. Returns a queue that will receive events."""
        async with self._lock:
            if user_id not in self._queues:
                self._queues[user_id] = asyncio.Queue()
            return self._queues[user_id]

    async def unsubscribe(self, user_id: uuid.UUID) -> None:
        """Unsubscribe from events for a user."""
        async with self._lock:
            if user_id in self._queues:
                del self._queues[user_id]

    async def publish(self, event: MemoryUpdateEvent) -> None:
        """Publish a memory update event to all subscribers for the user."""
        async with self._lock:
            queue = self._queues.get(event.user_id)
            if queue:
                try:
                    queue.put_nowait(event)
                    logger.debug("Published memory update event: user_id=%s, count=%s", event.user_id, event.count)
                except asyncio.QueueFull:
                    logger.warning("Event queue full for user %s, dropping event", event.user_id)
            else:
                logger.debug("No subscribers for user %s, event dropped", event.user_id)


# Global event bus instance
_event_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    """Get the global event bus instance."""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus


