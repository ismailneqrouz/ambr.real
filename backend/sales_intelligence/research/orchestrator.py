"""Research Orchestrator.

This does NOT perform research — CrewAI does. It *coordinates* it: queue a
request, hand the agent the current context (`get_context`), receive validated
results, merge + version them into the intelligence store, and publish events.
This is the contract every external research agent uses:

    context = orchestrator.get_context(subject)          # "give me the current context"
    ... agent researches externally ...
    orchestrator.submit_results(request_id, updates)     # "store these validated updates"

Submitted updates are validated (confidence range, shape) before they touch the
store, and each becomes a new version — the past is never overwritten.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.errors import NotFoundError, ValidationError
from backend.core.ids import new_id
from backend.sales_intelligence.core.store import IntelligenceStore
from backend.sales_intelligence.events import IntelligenceEvents
from backend.sales_intelligence.signals.models import SignalCategory
from backend.sales_intelligence.signals.service import SignalEngine
from backend.sales_intelligence.unified.service import UnifiedIntelligenceService
from backend.security.permissions import Permission
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class ResearchStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ResearchRequest:
    id: str
    tenant_id: str
    workspace_id: str
    subject_type: str
    subject_id: str
    research_type: str
    status: ResearchStatus = ResearchStatus.QUEUED
    requested_by: Optional[str] = None
    execution_id: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    merged_facets: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "subject_type": self.subject_type, "subject_id": self.subject_id,
            "research_type": self.research_type, "status": self.status.value,
            "requested_by": self.requested_by, "execution_id": self.execution_id,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "merged_facets": self.merged_facets,
        }


class ResearchOrchestrator:
    def __init__(
        self,
        *,
        store: IntelligenceStore,
        signals: SignalEngine,
        unified: UnifiedIntelligenceService,
        permissions: PermissionService,
        events: EventService,
        execution_os=None,   # Phase 5 ExecutionOSSDK (optional dispatch)
    ) -> None:
        self._store = store
        self._signals = signals
        self._unified = unified
        self._permissions = permissions
        self._events = events
        self._execution_os = execution_os
        self._lock = threading.RLock()
        self._requests: dict[str, ResearchRequest] = {}

    # --- coordinate -----------------------------------------------------------

    def request(
        self,
        ctx: RequestContext,
        *,
        subject_type: str,
        subject_id: str,
        research_type: str,
        agent_name: Optional[str] = None,
    ) -> ResearchRequest:
        self._permissions.require(ctx, Permission.REQUEST_RESEARCH.value)
        req = ResearchRequest(
            id=new_id("research"), tenant_id=ctx.require_tenant(), workspace_id=ctx.require_workspace(),
            subject_type=subject_type, subject_id=subject_id, research_type=research_type,
            requested_by=ctx.actor.id if ctx.actor else None,
        )
        # Optionally dispatch the research as a Phase 5 business execution (which
        # bridges to a Phase 4 AI execution). AMBR coordinates; CrewAI researches.
        if self._execution_os is not None and agent_name:
            execution = self._execution_os.executions.create(
                ctx, execution_type="ai.agent", entity_type=subject_type, entity_id=subject_id,
                inputs={"agent_name": agent_name, "expected_output": {"summary": "string"},
                        "research_type": research_type},
            )
            req.execution_id = execution.id
        with self._lock:
            self._requests[req.id] = req
        self._events.publish(ctx, IntelligenceEvents.RESEARCH_REQUESTED, {
            "request_id": req.id, "subject_type": subject_type, "subject_id": subject_id,
            "research_type": research_type,
        })
        return req

    def get_context(self, ctx: RequestContext, subject_type: str, subject_id: str) -> dict[str, Any]:
        """The current unified intelligence for a subject — what an agent reads."""
        return self._unified.get(ctx, subject_type, subject_id)

    def submit_results(
        self, ctx: RequestContext, request_id: str, updates: dict[str, Any]
    ) -> ResearchRequest:
        """Validate + merge an agent's results into the store (each a new version).

        `updates` shape:
          {
            "facets": [ {"intelligence_type": "profile.psychological",
                          "payload": {...}, "confidence": 0.8, "source": "ai"}, ... ],
            "signals": [ {"source": "...", "category": "news", "title": "...", ...} ]
          }
        """
        self._permissions.require(ctx, Permission.EDIT_INTELLIGENCE.value)
        with self._lock:
            req = self._requests.get(request_id)
        if not req or req.tenant_id != ctx.tenant_id:
            raise NotFoundError(f"research request {request_id} not found")

        req.status = ResearchStatus.RUNNING
        merged: list[str] = []
        for facet in updates.get("facets", []):
            self._validate_facet(facet)
            self._store.put(
                ctx, subject_type=req.subject_type, subject_id=req.subject_id,
                intelligence_type=facet["intelligence_type"], payload=facet["payload"],
                confidence=float(facet.get("confidence", 0.7)), source=facet.get("source", "ai"),
                merge=bool(facet.get("merge", True)),
            )
            merged.append(facet["intelligence_type"])

        for sig in updates.get("signals", []):
            self._signals.collect(
                ctx, source=sig.get("source", "research"),
                category=SignalCategory(sig.get("category", "other")),
                subject_type=req.subject_type, subject_id=req.subject_id,
                title=sig.get("title", ""), summary=sig.get("summary", ""),
                payload=sig.get("payload", {}), confidence=float(sig.get("confidence", 0.7)),
                importance=float(sig.get("importance", 0.5)), ai_generated=True,
            )

        req.status = ResearchStatus.COMPLETED
        req.completed_at = datetime.now(timezone.utc)
        req.merged_facets = merged
        self._events.publish(ctx, IntelligenceEvents.RESEARCH_COMPLETED, {
            "request_id": req.id, "subject_type": req.subject_type, "subject_id": req.subject_id,
            "facets": merged,
        })
        return req

    # --- track ----------------------------------------------------------------

    def get(self, ctx: RequestContext, request_id: str) -> ResearchRequest:
        with self._lock:
            req = self._requests.get(request_id)
        if not req or req.tenant_id != ctx.tenant_id or req.workspace_id != ctx.workspace_id:
            raise NotFoundError(f"research request {request_id} not found")
        return req

    def list(self, ctx: RequestContext) -> list[ResearchRequest]:
        self._permissions.require(ctx, Permission.VIEW_INTELLIGENCE.value)
        tenant, workspace = ctx.require_tenant(), ctx.require_workspace()
        with self._lock:
            return [r for r in self._requests.values() if r.tenant_id == tenant and r.workspace_id == workspace]

    @staticmethod
    def _validate_facet(facet: dict[str, Any]) -> None:
        if "intelligence_type" not in facet or "payload" not in facet:
            raise ValidationError("each facet needs intelligence_type and payload")
        conf = float(facet.get("confidence", 0.7))
        if not 0.0 <= conf <= 1.0:
            raise ValidationError("facet confidence must be between 0 and 1")
