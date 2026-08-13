"""Lead validators."""

from __future__ import annotations

from backend.core.errors import ValidationError
from backend.services.lead_service.models import Lead

_VALID_PRIORITIES = {"low", "medium", "high", "urgent"}


def validate_lead(lead: Lead) -> None:
    if lead.priority not in _VALID_PRIORITIES:
        raise ValidationError(
            f"invalid priority '{lead.priority}'", details={"allowed": sorted(_VALID_PRIORITIES)}
        )
    for name in ("lead_score", "intent_score", "fit_score", "engagement_score"):
        value = getattr(lead, name)
        if not 0.0 <= value <= 1.0:
            raise ValidationError(f"{name} must be between 0 and 1")
    if not lead.company_id and not lead.contact_id:
        raise ValidationError("a lead must reference at least a company or a contact")
