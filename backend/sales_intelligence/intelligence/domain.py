"""Typed single-facet intelligence engines.

Each is a `TypedIntelligence` bound to one `intelligence_type`. They enforce no
schema on the payload (CrewAI shapes it) but document the expected fields in
docstrings so agents and the frontend share a contract. Market intelligence is
workspace-scoped (subject = the workspace itself) rather than per-entity.
"""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.sales_intelligence.core.records import IntelligenceRecord
from backend.sales_intelligence.core.store import IntelligenceStore
from backend.sales_intelligence.events import IntelligenceEvents


class TypedIntelligence:
    def __init__(self, *, store: IntelligenceStore, intelligence_type: str, event_type: str) -> None:
        self._store = store
        self._type = intelligence_type
        self._event = event_type

    def put(
        self,
        ctx: RequestContext,
        *,
        subject_type: str,
        subject_id: str,
        data: dict[str, Any],
        confidence: float = 0.8,
        source: str = "enrichment",
        merge: bool = True,
    ) -> IntelligenceRecord:
        return self._store.put(
            ctx, subject_type=subject_type, subject_id=subject_id, intelligence_type=self._type,
            payload=data, confidence=confidence, source=source, merge=merge, event_type=self._event,
        )

    def get(self, ctx: RequestContext, subject_type: str, subject_id: str) -> Optional[IntelligenceRecord]:
        return self._store.get(ctx, subject_type, subject_id, self._type)


class CompanyIntelligence(TypedIntelligence):
    """Company profile (Part 4): industry, revenue, employees, growth, tech stack,
    funding, investors, hiring, competitors, ICP match, sales-cycle estimate, ..."""

    def __init__(self, *, store: IntelligenceStore) -> None:
        super().__init__(store=store, intelligence_type="company", event_type=IntelligenceEvents.COMPANY_ENRICHED)


class ContactIntelligence(TypedIntelligence):
    """Contact profile (Part 5): role, responsibilities, authority, influence,
    communication style, reporting structure, background, public presence, risk."""

    def __init__(self, *, store: IntelligenceStore) -> None:
        super().__init__(store=store, intelligence_type="contact", event_type=IntelligenceEvents.INTELLIGENCE_UPDATED)


class MarketIntelligence(TypedIntelligence):
    """Market intelligence (Part 10): industry trends, competitive landscape,
    growth, regulations, emerging tech, pricing, macro/regional factors.
    Subject is the workspace itself."""

    def __init__(self, *, store: IntelligenceStore) -> None:
        super().__init__(store=store, intelligence_type="market", event_type=IntelligenceEvents.INTELLIGENCE_UPDATED)

    def put_workspace(self, ctx: RequestContext, *, data: dict[str, Any], **kwargs) -> IntelligenceRecord:
        return self.put(ctx, subject_type="workspace", subject_id=ctx.require_workspace(), data=data, **kwargs)

    def get_workspace(self, ctx: RequestContext) -> Optional[IntelligenceRecord]:
        return self.get(ctx, "workspace", ctx.require_workspace())


class CompetitiveIntelligence(TypedIntelligence):
    """Competitive intelligence (Part 11): competitors, strengths/weaknesses,
    shared customers, tech comparison, alternatives, migration risk, win/loss."""

    def __init__(self, *, store: IntelligenceStore) -> None:
        super().__init__(store=store, intelligence_type="competitive", event_type=IntelligenceEvents.INTELLIGENCE_UPDATED)


class DigitalFootprint(TypedIntelligence):
    """Digital footprint (Part 9): website, socials, LinkedIn, GitHub, YouTube,
    podcasts, news mentions, events, blogs, recruitment, technology usage."""

    def __init__(self, *, store: IntelligenceStore) -> None:
        super().__init__(store=store, intelligence_type="digital_footprint", event_type=IntelligenceEvents.INTELLIGENCE_UPDATED)
