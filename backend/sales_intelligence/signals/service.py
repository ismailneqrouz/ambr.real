"""Signal Engine."""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.repositories.base import InMemoryStore, TenantScopedRepository
from backend.sales_intelligence.events import IntelligenceEvents
from backend.sales_intelligence.signals.models import Signal, SignalCategory
from backend.security.permissions import Permission
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class _SignalRepository(TenantScopedRepository[Signal]):
    collection_name = "intel_signals"
    workspace_scoped = True


class SignalEngine:
    def __init__(
        self,
        *,
        store: InMemoryStore,
        permissions: PermissionService,
        events: EventService,
        timeline=None,
    ) -> None:
        self._repo = _SignalRepository(store)
        self._permissions = permissions
        self._events = events
        self._timeline = timeline

    def collect(
        self,
        ctx: RequestContext,
        *,
        source: str,
        category: SignalCategory,
        subject_type: str,
        subject_id: str,
        title: str = "",
        summary: str = "",
        payload: Optional[dict[str, Any]] = None,
        confidence: float = 0.7,
        importance: float = 0.5,
        relationship: str = "about",
        ai_generated: bool = False,
    ) -> Signal:
        self._permissions.require(ctx, Permission.EDIT_INTELLIGENCE.value)
        signal = Signal(
            id=new_id("signal"), source=source, category=category, subject_type=subject_type,
            subject_id=subject_id, title=title, summary=summary, payload=payload or {},
            confidence=confidence, importance=importance, relationship=relationship,
            ai_generated=ai_generated,
        )
        created = self._repo.create(signal, ctx)
        self._events.publish(ctx, IntelligenceEvents.SIGNAL_COLLECTED, {
            "signal_id": created.id, "category": category.value,
            "subject_type": subject_type, "subject_id": subject_id,
        })
        if self._timeline is not None:
            try:
                self._timeline.record(
                    ctx, entity_type=subject_type, entity_id=subject_id,
                    event_type="signal.collected", metadata={"category": category.value, "source": source},
                )
            except Exception:  # noqa: BLE001
                pass
        return created

    def list_for_subject(
        self, ctx: RequestContext, subject_type: str, subject_id: str, *, limit: int = 200
    ) -> list[Signal]:
        self._permissions.require(ctx, Permission.VIEW_INTELLIGENCE.value)
        signals = self._repo.list(
            ctx, predicate=lambda s: s.subject_type == subject_type and s.subject_id == subject_id
        )
        signals.sort(key=lambda s: s.signal_time, reverse=True)
        return signals[:limit]

    def recent(self, ctx: RequestContext, *, limit: int = 100) -> list[Signal]:
        self._permissions.require(ctx, Permission.VIEW_INTELLIGENCE.value)
        signals = self._repo.list(ctx)
        signals.sort(key=lambda s: s.signal_time, reverse=True)
        return signals[:limit]

    def by_category(self, ctx: RequestContext, category: SignalCategory) -> list[Signal]:
        self._permissions.require(ctx, Permission.VIEW_INTELLIGENCE.value)
        return self._repo.list(ctx, predicate=lambda s: s.category == category)
