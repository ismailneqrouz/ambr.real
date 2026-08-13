"""Company business-rule validators.

Validators encode domain invariants independent of transport (they are not
Pydantic schemas — those validate wire shape at the API edge). They raise
`ValidationError` from the core taxonomy so the gateway maps them uniformly.
"""

from __future__ import annotations

import re

from backend.core.errors import ValidationError
from backend.services.company_service.models import Company

_DOMAIN_RE = re.compile(r"^([a-z0-9-]+\.)+[a-z]{2,}$", re.IGNORECASE)


def validate_company(company: Company) -> None:
    if not company.name.strip():
        raise ValidationError("company name is required")
    if company.domain and not _DOMAIN_RE.match(company.domain):
        raise ValidationError(f"invalid company domain: '{company.domain}'")
    if company.employees is not None and company.employees < 0:
        raise ValidationError("employees cannot be negative")
