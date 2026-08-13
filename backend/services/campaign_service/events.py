"""Campaign domain events."""

from __future__ import annotations


class CampaignEvents:
    CREATED = "campaign.created"
    UPDATED = "campaign.updated"
    STARTED = "campaign.started"
    COMPLETED = "campaign.completed"
    STATE_CHANGED = "campaign.state_changed"
    DELETED = "campaign.deleted"
