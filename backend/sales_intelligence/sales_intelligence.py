"""SalesIntelligence aggregate + builder.

Composes the Phase 6 engines over the shared IntelligenceStore and wires reuse of
existing infrastructure: the Phase 2 relationship engine + timeline, and the
Phase 3 graph service. Built once in the composition root after the domain layer,
context engine, and (optionally) the execution OS.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.repositories.base import InMemoryStore
from backend.sales_intelligence.buying_committee.service import BuyingCommitteeEngine
from backend.sales_intelligence.core.cache import IntelligenceCache
from backend.sales_intelligence.core.repository import InMemoryIntelligenceRepository
from backend.sales_intelligence.core.store import IntelligenceStore
from backend.sales_intelligence.intelligence.domain import (
    CompanyIntelligence,
    CompetitiveIntelligence,
    ContactIntelligence,
    DigitalFootprint,
    MarketIntelligence,
)
from backend.sales_intelligence.network.discovery import NetworkDiscovery
from backend.sales_intelligence.predictions.service import PredictionEngine, RecommendationEngine
from backend.sales_intelligence.profiles.service import ProfileEngine
from backend.sales_intelligence.research.orchestrator import ResearchOrchestrator
from backend.sales_intelligence.scoring.service import ScoringEngine
from backend.sales_intelligence.signals.service import SignalEngine
from backend.sales_intelligence.unified.service import UnifiedIntelligenceService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


@dataclass
class SalesIntelligence:
    store: IntelligenceStore
    cache: IntelligenceCache
    signals: SignalEngine
    scoring: ScoringEngine
    profiles: ProfileEngine
    predictions: PredictionEngine
    recommendations: RecommendationEngine
    company: CompanyIntelligence
    contact: ContactIntelligence
    market: MarketIntelligence
    competitive: CompetitiveIntelligence
    footprint: DigitalFootprint
    buying_committee: BuyingCommitteeEngine
    network: NetworkDiscovery
    unified: UnifiedIntelligenceService
    research: ResearchOrchestrator


def build_sales_intelligence(
    *,
    store: InMemoryStore,
    permissions: PermissionService,
    events: EventService,
    domains,                 # DomainSDK (Phase 2) — relationships + timeline + CRM reads
    graph=None,              # Phase 3 GraphService
    execution_os=None,       # Phase 5 ExecutionOSSDK (research dispatch)
) -> SalesIntelligence:
    relationships = domains.relationships
    timeline = domains.timeline

    intel_store = IntelligenceStore(
        repository=InMemoryIntelligenceRepository(store), permissions=permissions,
        events=events, timeline=timeline,
    )
    cache = IntelligenceCache()

    signals = SignalEngine(store=store, permissions=permissions, events=events, timeline=timeline)
    scoring = ScoringEngine(store=intel_store)
    profiles = ProfileEngine(store=intel_store)
    predictions = PredictionEngine(store=intel_store)
    recommendations = RecommendationEngine(store=intel_store)
    company = CompanyIntelligence(store=intel_store)
    contact = ContactIntelligence(store=intel_store)
    market = MarketIntelligence(store=intel_store)
    competitive = CompetitiveIntelligence(store=intel_store)
    footprint = DigitalFootprint(store=intel_store)
    buying_committee = BuyingCommitteeEngine(store=intel_store, relationships=relationships)
    network = NetworkDiscovery(
        domains=domains, relationships=relationships, graph=graph,
        permissions=permissions, events=events,
    )
    unified = UnifiedIntelligenceService(
        store=intel_store, signals=signals, buying_committee=buying_committee,
        cache=cache, permissions=permissions, graph=graph,
    )
    research = ResearchOrchestrator(
        store=intel_store, signals=signals, unified=unified, permissions=permissions,
        events=events, execution_os=execution_os,
    )

    return SalesIntelligence(
        store=intel_store, cache=cache, signals=signals, scoring=scoring, profiles=profiles,
        predictions=predictions, recommendations=recommendations, company=company, contact=contact,
        market=market, competitive=competitive, footprint=footprint, buying_committee=buying_committee,
        network=network, unified=unified, research=research,
    )
