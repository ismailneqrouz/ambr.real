"""Learning Pipeline (Part 13).

AMBR learns from executions by *collecting signals* — it does NOT train models.
For each execution it captures the chain: input context → prompt/agent version →
output → human changes → final result → business outcome → feedback. These signals
are stored (tenant/workspace scoped) for later offline analysis and to feed the
external intelligence layer; nothing here performs training or inference.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from backend.ai_control_plane.events import ControlPlaneEvents
from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.services.event_service import EventService


@dataclass
class LearningSignal:
    id: str
    tenant_id: str
    workspace_id: str
    execution_id: str
    agent_name: str
    agent_version: str
    prompt_version: str
    context_keys: list[str] = field(default_factory=list)
    output: dict[str, Any] = field(default_factory=dict)
    human_changes: Optional[dict[str, Any]] = None
    final_result: Optional[dict[str, Any]] = None
    business_outcome: Optional[str] = None       # e.g. "meeting_booked", "deal_won"
    feedback: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class LearningPipeline:
    def __init__(self, *, events: EventService) -> None:
        self._events = events
        self._lock = threading.RLock()
        self._signals: list[LearningSignal] = []

    def store(
        self,
        ctx: RequestContext,
        *,
        execution_id: str,
        agent_name: str,
        agent_version: str,
        prompt_version: str,
        context_keys: list[str],
        output: dict[str, Any],
        **extra: Any,
    ) -> LearningSignal:
        signal = LearningSignal(
            id=new_id("learn"),
            tenant_id=ctx.require_tenant(),
            workspace_id=ctx.require_workspace(),
            execution_id=execution_id,
            agent_name=agent_name,
            agent_version=agent_version,
            prompt_version=prompt_version,
            context_keys=context_keys,
            output=output,
            human_changes=extra.get("human_changes"),
            final_result=extra.get("final_result"),
            business_outcome=extra.get("business_outcome"),
            feedback=extra.get("feedback"),
        )
        with self._lock:
            self._signals.append(signal)
        self._events.publish(ctx, ControlPlaneEvents.LEARNING_SIGNAL, {"execution_id": execution_id})
        return signal

    def list_for_tenant(self, ctx: RequestContext, *, limit: int = 200) -> list[LearningSignal]:
        tenant = ctx.require_tenant()
        with self._lock:
            return [s for s in self._signals if s.tenant_id == tenant][-limit:]
