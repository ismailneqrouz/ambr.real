"""IntelligenceStore — the shared versioned intelligence service.

`put` creates or *versions* the record for `(subject, intelligence_type)`:
appending a `RecordVersion`, bumping the version, updating freshness/confidence,
and (for merges) shallow-merging the payload. Reads are permission-gated; writes
require `can_edit_intelligence`. Every change publishes an event and records a
timeline entry on the *subject's own* Phase 2 timeline, so intelligence updates
appear inline with the entity's business history (a Part 22 reuse win — no
separate timeline system).
"""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.errors import NotFoundError
from backend.core.ids import new_id
from backend.sales_intelligence.core.records import (
    IntelligenceRecord,
    RecordVersion,
    VerificationStatus,
)
from backend.sales_intelligence.core.repository import InMemoryIntelligenceRepository
from backend.sales_intelligence.events import IntelligenceEvents
from backend.security.permissions import Permission
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService

_SOURCE_VERIFICATION = {
    "human": VerificationStatus.HUMAN_VERIFIED,
    "manual": VerificationStatus.HUMAN_VERIFIED,
    "ai": VerificationStatus.AI_GENERATED,
    "enrichment": VerificationStatus.AI_GENERATED,
    "derived": VerificationStatus.AI_GENERATED,
}


class IntelligenceStore:
    def __init__(
        self,
        *,
        repository: InMemoryIntelligenceRepository,
        permissions: PermissionService,
        events: EventService,
        timeline=None,   # Phase 2 TimelineService (optional; reused, not rebuilt)
    ) -> None:
        self._repo = repository
        self._permissions = permissions
        self._events = events
        self._timeline = timeline

    # --- write ----------------------------------------------------------------

    def put(
        self,
        ctx: RequestContext,
        *,
        subject_type: str,
        subject_id: str,
        intelligence_type: str,
        payload: dict[str, Any],
        confidence: float = 0.8,
        source: str = "ai",
        merge: bool = False,
        event_type: str = IntelligenceEvents.INTELLIGENCE_UPDATED,
    ) -> IntelligenceRecord:
        self._permissions.require(ctx, Permission.EDIT_INTELLIGENCE.value)
        existing = self._repo.find_by_key(ctx, subject_type, subject_id, intelligence_type)
        verification = _SOURCE_VERIFICATION.get(source, VerificationStatus.UNVERIFIED)

        if existing is None:
            record = IntelligenceRecord(
                id=new_id("intel"), subject_type=subject_type, subject_id=subject_id,
                intelligence_type=intelligence_type, payload=dict(payload), confidence=confidence,
                source=source, verification=verification, version=1,
            )
            record.history.append(RecordVersion(
                version=1, payload=dict(payload), confidence=confidence, source=source,
                actor=ctx.actor.id if ctx.actor else None,
            ))
            saved = self._repo.create(record, ctx)
        else:
            new_payload = {**existing.payload, **payload} if merge else dict(payload)
            existing.payload = new_payload
            existing.confidence = confidence
            existing.source = source
            existing.verification = verification
            existing.version += 1
            from datetime import datetime, timezone

            existing.freshness = datetime.now(timezone.utc)
            existing.history.append(RecordVersion(
                version=existing.version, payload=dict(new_payload), confidence=confidence,
                source=source, actor=ctx.actor.id if ctx.actor else None,
            ))
            saved = self._repo.save(existing, ctx)

        self._events.publish(ctx, event_type, {
            "id": saved.id, "subject_type": subject_type, "subject_id": subject_id,
            "intelligence_type": intelligence_type, "version": saved.version,
        })
        self._record_timeline(ctx, saved)
        return saved

    def verify(self, ctx: RequestContext, record_id: str) -> IntelligenceRecord:
        self._permissions.require(ctx, Permission.EDIT_INTELLIGENCE.value)
        record = self._repo.find_by_id(record_id, ctx)
        if not record:
            raise NotFoundError(f"intelligence record {record_id} not found")
        record.verification = VerificationStatus.HUMAN_VERIFIED
        return self._repo.save(record, ctx)

    # --- read -----------------------------------------------------------------

    def get(
        self, ctx: RequestContext, subject_type: str, subject_id: str, intelligence_type: str
    ) -> Optional[IntelligenceRecord]:
        self._permissions.require(ctx, Permission.VIEW_INTELLIGENCE.value)
        return self._repo.find_by_key(ctx, subject_type, subject_id, intelligence_type)

    def list_for_subject(
        self, ctx: RequestContext, subject_type: str, subject_id: str
    ) -> list[IntelligenceRecord]:
        self._permissions.require(ctx, Permission.VIEW_INTELLIGENCE.value)
        return self._repo.list_for_subject(ctx, subject_type, subject_id)

    def history(
        self, ctx: RequestContext, subject_type: str, subject_id: str, intelligence_type: str
    ) -> list[RecordVersion]:
        record = self.get(ctx, subject_type, subject_id, intelligence_type)
        return list(record.history) if record else []

    # --- internal -------------------------------------------------------------

    def _record_timeline(self, ctx: RequestContext, record: IntelligenceRecord) -> None:
        if self._timeline is None:
            return
        try:
            self._timeline.record(
                ctx, entity_type=record.subject_type, entity_id=record.subject_id,
                event_type="intelligence.updated",
                metadata={"intelligence_type": record.intelligence_type, "version": record.version},
            )
        except Exception:  # noqa: BLE001 - timeline is best-effort
            pass
