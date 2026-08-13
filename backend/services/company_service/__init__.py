"""Company service (Part 3) — company intelligence foundation.

Owns the Company business object and its lifecycle. Companies sit at the root of
the sales graph: Company → Contacts → Leads → Deals → Campaigns.
"""

from backend.services.company_service.models import Company
from backend.services.company_service.repository import InMemoryCompanyRepository
from backend.services.company_service.service import CompanyService

__all__ = ["Company", "InMemoryCompanyRepository", "CompanyService"]
