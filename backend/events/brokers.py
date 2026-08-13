"""Durable message-broker adapters (prepared).

At scale the in-memory bus is replaced by a durable broker for asynchronous,
at-least-once delivery across service instances. Each adapter satisfies the same
`EventBus` shape (publish/subscribe). Partitioning by `tenant_id` preserves
per-tenant ordering while allowing horizontal scale.

Not implemented in the foundation phase.
"""

from __future__ import annotations

from backend.models import Event


class KafkaEventBus:
    """Publishes to Kafka topics; partitions by tenant_id for ordered fan-out."""

    def __init__(self, bootstrap_servers: str, *, topic_prefix: str = "ambr") -> None:
        self.bootstrap_servers = bootstrap_servers
        self.topic_prefix = topic_prefix

    def publish(self, event: Event) -> None:  # pragma: no cover - stub
        raise NotImplementedError("KafkaEventBus is prepared, not implemented")

    def subscribe(self, event_type: str, handler) -> None:  # pragma: no cover - stub
        raise NotImplementedError


class RabbitMQEventBus:
    def __init__(self, url: str) -> None:
        self.url = url

    def publish(self, event: Event) -> None:  # pragma: no cover - stub
        raise NotImplementedError("RabbitMQEventBus is prepared, not implemented")

    def subscribe(self, event_type: str, handler) -> None:  # pragma: no cover - stub
        raise NotImplementedError


class RedisStreamsEventBus:
    def __init__(self, url: str) -> None:
        self.url = url

    def publish(self, event: Event) -> None:  # pragma: no cover - stub
        raise NotImplementedError("RedisStreamsEventBus is prepared, not implemented")

    def subscribe(self, event_type: str, handler) -> None:  # pragma: no cover - stub
        raise NotImplementedError
