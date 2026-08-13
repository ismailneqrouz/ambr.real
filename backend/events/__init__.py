"""Event system.

Producers publish domain `Event`s through the `EventBus` abstraction. The bus
persists them (via the event repository) and fans them out to subscribers. The
in-memory bus is synchronous; the Kafka/RabbitMQ/Redis-Streams adapters are
prepared for asynchronous, durable, at-least-once delivery at scale.
"""

from backend.events.bus import EventBus, EventHandler, InMemoryEventBus
from backend.events.types import EventType

__all__ = ["EventBus", "EventHandler", "InMemoryEventBus", "EventType"]
