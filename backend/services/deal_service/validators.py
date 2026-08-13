"""Deal validators."""

from __future__ import annotations

from backend.core.errors import ValidationError
from backend.services.deal_service.models import Deal


def validate_deal(deal: Deal) -> None:
    if deal.value < 0:
        raise ValidationError("deal value cannot be negative")
    if not 0.0 <= deal.probability <= 1.0:
        raise ValidationError("probability must be between 0 and 1")
    if len(deal.currency) != 3:
        raise ValidationError("currency must be a 3-letter ISO code")
    if not deal.company_id and not deal.lead_id:
        raise ValidationError("a deal must reference a company or a lead")
