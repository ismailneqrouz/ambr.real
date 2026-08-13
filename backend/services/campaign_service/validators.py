"""Campaign validators."""

from __future__ import annotations

from backend.core.errors import ValidationError
from backend.services.campaign_service.models import Campaign, CampaignType

_VALID_TYPES = {
    CampaignType.EMAIL, CampaignType.LINKEDIN, CampaignType.CALLING,
    CampaignType.CONTENT, CampaignType.AI,
}


def validate_campaign(campaign: Campaign) -> None:
    if not campaign.name.strip():
        raise ValidationError("campaign name is required")
    if campaign.type not in _VALID_TYPES:
        raise ValidationError(
            f"invalid campaign type '{campaign.type}'", details={"allowed": sorted(_VALID_TYPES)}
        )


def validate_ready_to_launch(campaign: Campaign) -> None:
    """Guard used before READY→RUNNING: a launching campaign needs an audience."""
    if not campaign.lead_ids and not campaign.target_audience:
        raise ValidationError("cannot launch a campaign with no audience or leads")
