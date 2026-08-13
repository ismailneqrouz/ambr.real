"""Workers — asynchronous reactions to domain events.

Workers subscribe to the event bus and perform side effects out of the request
path (projections, notifications, downstream sync). In the foundation phase they
run in-process via the synchronous bus; at scale they become separate consumer
processes reading from Kafka/RabbitMQ/Redis Streams with no handler code change.
"""

from backend.workers.registration import register_workers

__all__ = ["register_workers"]
