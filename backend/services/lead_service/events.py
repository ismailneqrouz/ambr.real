"""Lead domain events."""

from __future__ import annotations


class LeadEvents:
    CREATED = "lead.created"
    UPDATED = "lead.updated"
    QUALIFIED = "lead.qualified"
    CONTACTED = "lead.contacted"
    CONVERTED = "lead.converted"
    STATE_CHANGED = "lead.state_changed"
    DELETED = "lead.deleted"
