"""Network Discovery.

When a target company enters, AMBR mines its *existing* CRM + relationship graph
for warm paths: contacts already known there, existing leads/deals, industry
peers, and graph neighbors. Discovered links are written into the Phase 2
relationship engine (Neo4j-ready) and emitted as events.

What AMBR can derive from its own data it discovers here; richer connections
(employee moved, shared investor, university, former colleague, advisor overlap)
require external data — those are recorded via `record_connection` when an
enrichment signal or a CrewAI research result supplies the evidence. AMBR stores
the connection; it does not invent it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from backend.core.context import RequestContext
from backend.sales_intelligence.events import IntelligenceEvents
from backend.security.permissions import Permission
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


@dataclass
class DiscoveryResult:
    company_id: str
    contacts: list[dict[str, Any]] = field(default_factory=list)
    leads: list[str] = field(default_factory=list)
    deals: list[str] = field(default_factory=list)
    industry_peers: list[dict[str, Any]] = field(default_factory=list)
    graph_neighbors: list[dict[str, Any]] = field(default_factory=list)
    created_relationships: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_id": self.company_id, "contacts": self.contacts, "leads": self.leads,
            "deals": self.deals, "industry_peers": self.industry_peers,
            "graph_neighbors": self.graph_neighbors, "created_relationships": self.created_relationships,
        }


class NetworkDiscovery:
    def __init__(
        self,
        *,
        domains,           # DomainSDK
        relationships,     # RelationshipEngine (Phase 2)
        graph=None,        # GraphService (Phase 3)
        permissions: PermissionService,
        events: EventService,
    ) -> None:
        self._domains = domains
        self._relationships = relationships
        self._graph = graph
        self._permissions = permissions
        self._events = events

    def discover(self, ctx: RequestContext, company_id: str) -> DiscoveryResult:
        self._permissions.require(ctx, Permission.VIEW_INTELLIGENCE.value)
        result = DiscoveryResult(company_id=company_id)
        company = self._domains.companies.find(ctx, company_id)

        # Contacts already known at the company.
        for c in self._domains.contacts.list_for_company(ctx, company_id):
            result.contacts.append({"id": c.id, "name": c.name, "title": c.title})

        # Existing leads / deals referencing the company.
        result.leads = [l.id for l in self._domains.leads.list_for_company(ctx, company_id)]
        result.deals = [d.id for d in self._domains.deals.list(ctx) if d.company_id == company_id]

        # Industry peers already in the CRM (a warm-intro / competitor seam).
        if company and company.industry:
            peers = [
                {"id": p.id, "name": p.name}
                for p in self._domains.companies.list(ctx)
                if p.id != company_id and p.industry == company.industry
            ]
            result.industry_peers = peers
            for peer in peers:
                self._relationships.relate(
                    ctx, from_type="company", from_id=company_id,
                    to_type="company", to_id=peer["id"], kind="same_industry",
                )
                result.created_relationships += 1

        # Existing graph neighbors.
        if self._graph is not None:
            sg = self._graph.subgraph(ctx, "company", company_id, depth=2)
            result.graph_neighbors = [n for n in sg.nodes if not (n["type"] == "company" and n["id"] == company_id)]

        self._events.publish(ctx, IntelligenceEvents.RELATIONSHIP_CREATED, {
            "company_id": company_id, "created": result.created_relationships,
            "subject_type": "company", "subject_id": company_id,
        })
        return result

    def record_connection(
        self,
        ctx: RequestContext,
        *,
        from_type: str,
        from_id: str,
        to_type: str,
        to_id: str,
        kind: str,
        evidence: Optional[dict[str, Any]] = None,
    ) -> None:
        """Store an externally-evidenced connection (from enrichment / research)."""
        self._permissions.require(ctx, Permission.EDIT_INTELLIGENCE.value)
        self._relationships.relate(ctx, from_type=from_type, from_id=from_id, to_type=to_type, to_id=to_id, kind=kind)
        self._events.publish(ctx, IntelligenceEvents.RELATIONSHIP_CREATED, {
            "kind": kind, "subject_type": from_type, "subject_id": from_id, "evidence": evidence or {},
        })
