"""Event service.

A thin, context-aware facade over the `EventBus`. It stamps every published
event with the active tenant/workspace/actor/request so producers only supply
the event type and payload. This is what `sdk.events.publish(...)` calls.
"""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.events.bus import EventBus, EventHandler
from backend.models import Event


class EventService:
    def __init__(self, bus: EventBus) -> None:
        self._bus = bus

    def publish(
        self,
        ctx: RequestContext,
        event_type: str,
        payload: Optional[dict[str, Any]] = None,
    ) -> Event:
        event = Event(
            event_id=new_id("evt"),
            event_type=event_type,
            tenant_id=ctx.tenant_id,
            workspace_id=ctx.workspace_id,
            organization_id=ctx.organization_id,
            actor=ctx.actor.id if ctx.actor else None,
            request_id=ctx.request_id,
            payload=payload or {},
        )
        self._bus.publish(event)
        return event

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        self._bus.subscribe(event_type, handler)
