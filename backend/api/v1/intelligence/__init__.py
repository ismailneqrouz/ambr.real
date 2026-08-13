"""Sales Intelligence API routers (Phase 6).

Under `/api/v1/intelligence`: unified intelligence, signals, scores, profiles,
predictions, recommendations, buying committee, relationships/discovery, domain
facets (company/market/competitive/footprint), and the research orchestrator.
Workspace-scoped and permission-gated (`can_view_intelligence` to read,
`can_edit_intelligence` to write, `can_request_research` to queue research).
"""

from fastapi import APIRouter

from backend.api.v1.intelligence import (
    entity,
    facets,
    relationships,
    research,
    signals,
    unified,
)

intelligence_router = APIRouter(prefix="/intelligence")
# Register specific static-prefix routers BEFORE the unified catch-all
# (`/{subject_type}/{subject_id}`), so e.g. `/signals/recent` and `/facets/market`
# are not swallowed by the two-segment unified route.
for module in (signals, entity, facets, relationships, research, unified):
    intelligence_router.include_router(module.router)

__all__ = ["intelligence_router"]
