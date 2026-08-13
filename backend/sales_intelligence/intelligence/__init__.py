"""Domain intelligence engines (Parts 4, 5, 9, 10, 11).

Company, Contact, Market, Competitive intelligence and Digital Footprint are all
single-facet versioned intelligence about an entity, so they share one thin base
(`TypedIntelligence`) over the store rather than five duplicated services.
"""

from backend.sales_intelligence.intelligence.domain import (
    CompanyIntelligence,
    CompetitiveIntelligence,
    ContactIntelligence,
    DigitalFootprint,
    MarketIntelligence,
    TypedIntelligence,
)

__all__ = [
    "TypedIntelligence",
    "CompanyIntelligence",
    "ContactIntelligence",
    "MarketIntelligence",
    "CompetitiveIntelligence",
    "DigitalFootprint",
]
