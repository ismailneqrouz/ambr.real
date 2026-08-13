"""Communication validators."""

from __future__ import annotations

from backend.core.errors import ValidationError
from backend.services.communication_service.models import (
    Communication,
    CommunicationDirection,
    CommunicationType,
)

_VALID_TYPES = {
    CommunicationType.EMAIL, CommunicationType.CALL, CommunicationType.WHATSAPP,
    CommunicationType.LINKEDIN, CommunicationType.MESSAGE,
}
_VALID_DIRECTIONS = {CommunicationDirection.OUTBOUND, CommunicationDirection.INBOUND}


def validate_communication(comm: Communication) -> None:
    if comm.type not in _VALID_TYPES:
        raise ValidationError(f"invalid communication type '{comm.type}'")
    if comm.direction not in _VALID_DIRECTIONS:
        raise ValidationError(f"invalid direction '{comm.direction}'")
    if not comm.lead_id and not comm.company_id and not comm.contact_id:
        raise ValidationError("a communication must reference a lead, company, or contact")
    if comm.duration_seconds is not None and comm.duration_seconds < 0:
        raise ValidationError("duration cannot be negative")
