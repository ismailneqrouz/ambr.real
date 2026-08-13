"""AI Control Plane API routers (Phase 4).

Every AI capability is reached through these endpoints under `/api/v1/ai` — no
frontend path talks to CrewAI or Temporal directly. Handlers are thin: validate,
call the SDK control-plane namespace under a workspace-scoped context, shape the
response. Realtime updates flow over the WebSocket in `realtime.py`.
"""

from fastapi import APIRouter

from backend.api.v1.ai import agents, approvals, executions, monitoring, realtime, tools

ai_router = APIRouter(prefix="/ai")
for module in (agents, tools, executions, approvals, monitoring):
    ai_router.include_router(module.router)
# The WebSocket route is registered directly (no prefix router include for WS).
ai_router.include_router(realtime.router)

__all__ = ["ai_router"]
