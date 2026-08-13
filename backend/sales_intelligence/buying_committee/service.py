"""Buying Committee Engine.

Identifies and stores the committee behind an opportunity — champion, decision
maker, economic/technical buyer, procurement, legal, influencers, blockers,
executive sponsor — with per-member influence/authority/confidence and a
communication graph + decision flow. The committee is persisted as a versioned
intelligence record (so its evolution is tracked automatically), and each known
member is linked to the company in the Phase 2 relationship graph so the
stakeholder graph is queryable and Neo4j-ready.
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.sales_intelligence.core.store import IntelligenceStore
from backend.sales_intelligence.events import IntelligenceEvents

COMMITTEE_ROLES = [
    "champion", "decision_maker", "economic_buyer", "technical_buyer",
    "procurement", "legal", "influencer", "blocker", "executive_sponsor",
]

_TYPE = "buying_committee"


class BuyingCommitteeEngine:
    def __init__(self, *, store: IntelligenceStore, relationships=None) -> None:
        self._store = store
        self._relationships = relationships

    def get(self, ctx: RequestContext, subject_type: str, subject_id: str) -> dict[str, Any]:
        record = self._store.get(ctx, subject_type, subject_id, _TYPE)
        if record:
            return record.payload
        return {"members": [], "decision_flow": [], "communication_graph": [], "unknown_members": 0}

    def upsert_member(
        self,
        ctx: RequestContext,
        *,
        subject_type: str,
        subject_id: str,
        contact_id: str,
        role: str,
        name: str = "",
        influence: float = 0.5,
        authority: float = 0.5,
        confidence: float = 0.6,
        known: bool = True,
    ) -> dict[str, Any]:
        committee = self.get(ctx, subject_type, subject_id)
        members = [m for m in committee.get("members", []) if m.get("contact_id") != contact_id]
        members.append({
            "contact_id": contact_id, "name": name, "role": role,
            "influence": influence, "authority": authority, "confidence": confidence, "known": known,
        })
        committee["members"] = members
        committee["unknown_members"] = sum(1 for m in members if not m.get("known"))
        self._save(ctx, subject_type, subject_id, committee)

        # Link the member into the relationship graph (stakeholder graph seam).
        if self._relationships is not None and known:
            try:
                self._relationships.relate(
                    ctx, from_type="contact", from_id=contact_id,
                    to_type=subject_type, to_id=subject_id, kind=f"committee:{role}",
                )
            except Exception:  # noqa: BLE001
                pass
        return committee

    def set_decision_flow(self, ctx, subject_type, subject_id, flow: list[dict]) -> dict[str, Any]:
        committee = self.get(ctx, subject_type, subject_id)
        committee["decision_flow"] = flow
        self._save(ctx, subject_type, subject_id, committee)
        return committee

    def set_communication_graph(self, ctx, subject_type, subject_id, edges: list[dict]) -> dict[str, Any]:
        committee = self.get(ctx, subject_type, subject_id)
        committee["communication_graph"] = edges
        self._save(ctx, subject_type, subject_id, committee)
        return committee

    def _save(self, ctx: RequestContext, subject_type: str, subject_id: str, committee: dict) -> None:
        self._store.put(
            ctx, subject_type=subject_type, subject_id=subject_id, intelligence_type=_TYPE,
            payload=committee, confidence=0.7, source="ai",
            event_type=IntelligenceEvents.BUYING_COMMITTEE_UPDATED,
        )
