"""Context & Memory Engine API routers (Phase 3).

Under `/api/v1/context`: grounded-context assembly, semantic memory, knowledge
search, graph queries, and unified semantic search. Workspace-scoped and
permission-gated like every other AMBR surface.
"""

from fastapi import APIRouter

from backend.api.v1.context import graph, grounded, knowledge, memory, search

context_router = APIRouter(prefix="/context")
for module in (grounded, search, memory, knowledge, graph):
    context_router.include_router(module.router)

__all__ = ["context_router"]
