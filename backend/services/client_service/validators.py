"""Client validators."""

from __future__ import annotations

from backend.core.errors import ValidationError
from backend.services.client_service.models import Client


def validate_client(client: Client) -> None:
    if not client.name.strip():
        raise ValidationError("client name is required")
    if not 0.0 <= client.health_score <= 1.0:
        raise ValidationError("health_score must be between 0 and 1")
