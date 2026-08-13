"""Company domain events."""

from __future__ import annotations


class CompanyEvents:
    CREATED = "company.created"
    UPDATED = "company.updated"
    ENRICHED = "company.enriched"
    STATE_CHANGED = "company.state_changed"
    DELETED = "company.deleted"
