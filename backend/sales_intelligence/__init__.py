"""AMBR Sales Intelligence Platform (Phase 6).

Transforms AMBR from a CRM into an AI-native Sales Intelligence Operating System.
CrewAI generates intelligence; AMBR **stores, organizes, validates, versions,
connects, serves, and visualizes** it. This module builds no AI reasoning — it is
the permanent, versioned, trusted intelligence backbone that hundreds of external
research agents read from ("give me the current context") and write back to
("store these validated intelligence updates").

Design (Part 22 — reduce duplication, shared services): almost every "engine" in
the spec is structurally the same thing — a *versioned, confidence-scored,
timeline-tracked container of intelligence about an entity that agents populate*.
So the leverage point is one shared primitive, `core.IntelligenceStore`, and the
domain engines (profiles, predictions, recommendations, company/contact/market/
competitive intelligence, digital footprint, scores) are thin typed wrappers over
it. Signals, buying committees, network discovery, and the research orchestrator
are the pieces with genuinely distinct shapes.

Composition (`sales_intelligence.py`):

    SalesIntelligence
      ├─ IntelligenceStore     versioned records (the shared primitive)
      ├─ IntelligenceCache     version-aware, workspace-isolated, event-invalidated
      ├─ SignalEngine          unified signal pipeline (Part 2)
      ├─ ScoringEngine         reusable score framework (Part 8)
      ├─ ProfileEngine         13 versioned profile containers (Part 7)
      ├─ BuyingCommitteeEngine committee roles + influence/authority graph (Part 6)
      ├─ NetworkDiscovery      connection discovery across CRM + graph (Part 3)
      ├─ PredictionEngine      versioned predictions (Part 12)
      ├─ RecommendationEngine  versioned recommendations (Part 13)
      ├─ Company/Contact/Market/Competitive/DigitalFootprint  (Parts 4,5,10,11,9)
      ├─ UnifiedIntelligence   assembles everything for one entity (Part 1)
      └─ ResearchOrchestrator  coordinates CrewAI research (Part 16)
"""

from backend.sales_intelligence.sales_intelligence import (
    SalesIntelligence,
    build_sales_intelligence,
)

__all__ = ["SalesIntelligence", "build_sales_intelligence"]
