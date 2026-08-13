"""Execution OS API routers (Phase 5).

Under `/api/v1/operations`: business executions, automations, approvals, human
tasks, notifications, schedules, queues, resources, and metrics. Workspace-scoped
and permission-gated. Realtime updates flow over the shared Phase 4 WebSocket
(`/api/v1/ai/realtime/ws`), which now forwards `execution.*` / `automation.*` /
`approval.*` events too.
"""

from fastapi import APIRouter

from backend.api.v1.operations import (
    approvals,
    automations,
    executions,
    human_tasks,
    monitoring,
    notifications,
    schedules,
)

operations_router = APIRouter(prefix="/operations")
for module in (executions, automations, approvals, human_tasks, notifications, schedules, monitoring):
    operations_router.include_router(module.router)

__all__ = ["operations_router"]
