"""Sales Intelligence event catalog (Part 18)."""

from __future__ import annotations


class IntelligenceEvents:
    SIGNAL_COLLECTED = "intel.signal.collected"
    COMPANY_ENRICHED = "intel.company.enriched"
    RELATIONSHIP_CREATED = "intel.relationship.created"
    BUYING_COMMITTEE_UPDATED = "intel.buying_committee.updated"
    PROFILE_UPDATED = "intel.profile.updated"
    INTELLIGENCE_UPDATED = "intel.record.updated"
    PREDICTION_GENERATED = "intel.prediction.generated"
    RECOMMENDATION_UPDATED = "intel.recommendation.updated"
    SCORE_UPDATED = "intel.score.updated"
    RESEARCH_REQUESTED = "intel.research.requested"
    RESEARCH_COMPLETED = "intel.research.completed"
    HEALTH_SCORE_CHANGED = "intel.health.changed"
    MOMENTUM_CHANGED = "intel.momentum.changed"
