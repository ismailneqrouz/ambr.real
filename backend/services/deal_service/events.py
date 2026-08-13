"""Deal domain events."""

from __future__ import annotations


class DealEvents:
    CREATED = "deal.created"
    UPDATED = "deal.updated"
    STAGE_CHANGED = "deal.stage_changed"
    WON = "deal.won"
    LOST = "deal.lost"
    DELETED = "deal.deleted"
