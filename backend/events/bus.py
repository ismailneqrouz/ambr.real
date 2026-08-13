"""Event bus abstraction + in-memory synchronous implementation.

`EventBus` is the contract. `InMemoryEventBus` persists each event through the
event repository (so events are queryable/auditable) and dispatches to registered
handlers synchronously. Handler failures are isolated and logged — one bad
subscriber must never break publication or other subscribers.
"""

from __future__ import annotations

from typing import Callable, Protocol

from backend.core.logging import get_logger
from backend.models import Event
from backend.repositories.memory.platform import InMemoryEventRepository

logger = get_logger("ambr.events")

EventHandler = Callable[[Event], None]


class EventBus(Protocol):
    def publish(self, event: Event) -> None: ...
    def subscribe(self, event_type: str, handler: EventHandler) -> None: ...


class InMemoryEventBus:
    """Synchronous, in-process bus. Durable via the event repository."""

    def __init__(self, repository: InMemoryEventRepository) -> None:
        self._repository = repository
        self._handlers: dict[str, list[EventHandler]] = {}
        self._wildcard: list[EventHandler] = []

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        if event_type == "*":
            self._wildcard.append(handler)
        else:
            self._handlers.setdefault(event_type, []).append(handler)

    def publish(self, event: Event) -> None:
        # 1) Durably record the event first, so it survives handler failures.
        self._repository.append(event)
        logger.info("event published: %s", event.event_type)

        # 2) Fan out. Isolate each handler.
        handlers = list(self._handlers.get(event.event_type, [])) + list(self._wildcard)
        for handler in handlers:
            try:
                handler(event)
            except Exception:  # noqa: BLE001 - subscriber isolation is intentional
                logger.exception(
                    "event handler failed for %s; continuing", event.event_type
                )
