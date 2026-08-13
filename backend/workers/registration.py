"""Worker registration — subscribe handlers to the event bus.

Called once after the kernel is built. Each handler is deliberately small and
side-effect isolated (the bus already isolates handler failures). Handlers
receive the raw `Event`; they must not assume an ambient RequestContext, because
at scale they run in a different process from the producer.
"""

from __future__ import annotations

from backend.core.logging import get_logger
from backend.events.types import EventType
from backend.models import Event
from backend.sdk.sdk import AmbrSDK

logger = get_logger("ambr.workers")


def register_workers(sdk: AmbrSDK) -> None:
    def on_agent_started(event: Event) -> None:
        logger.info(
            "worker: agent execution started tenant=%s workspace=%s payload=%s",
            event.tenant_id, event.workspace_id, event.payload,
        )

    def on_settings_changed(event: Event) -> None:
        # Example projection point: invalidate a config cache, notify admins, etc.
        logger.info("worker: settings changed tenant=%s %s", event.tenant_id, event.payload)

    def on_any(event: Event) -> None:
        # Wildcard observer — useful for a firehose/metrics sink.
        logger.debug("worker: observed %s", event.event_type)

    sdk.events.subscribe(EventType.AGENT_EXECUTION_STARTED.value, on_agent_started)
    sdk.events.subscribe(EventType.SETTINGS_CHANGED.value, on_settings_changed)
    sdk.events.subscribe("*", on_any)
    logger.info("workers registered")
