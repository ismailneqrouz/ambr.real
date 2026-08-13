"""Phase 2 domain API routers.

Each domain gets a versioned, permission-gated router under `/api/v1`. Handlers
stay thin: validate the wire shape (Pydantic), call the SDK domain service under
a workspace-scoped context, and shape the response. All business rules, lifecycle
enforcement, events, timeline, and audit happen in the services beneath.
"""

from fastapi import APIRouter

from backend.api.v1.domains import (
    analytics,
    campaigns,
    clients,
    communications,
    companies,
    contacts,
    deals,
    knowledge,
    leads,
    meetings,
    tasks,
    timeline,
)

domains_router = APIRouter()
for module in (
    companies,
    clients,
    contacts,
    leads,
    deals,
    campaigns,
    communications,
    meetings,
    tasks,
    knowledge,
    timeline,
    analytics,
):
    domains_router.include_router(module.router)

__all__ = ["domains_router"]
