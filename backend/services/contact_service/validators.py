"""Contact validators."""

from __future__ import annotations

import re

from backend.core.errors import ValidationError
from backend.services.contact_service.models import Contact

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_contact(contact: Contact) -> None:
    if not contact.name.strip():
        raise ValidationError("contact name is required")
    if contact.email and not _EMAIL_RE.match(contact.email):
        raise ValidationError(f"invalid contact email: '{contact.email}'")
    if not 0.0 <= contact.influence_level <= 1.0:
        raise ValidationError("influence_level must be between 0 and 1")
