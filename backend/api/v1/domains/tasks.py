"""Tasks router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.task_service.models import Task
from backend.services.task_service.schemas import TaskCreate, TaskOut, TaskStateChange, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _out(t: Task) -> TaskOut:
    return TaskOut(
        id=t.id, title=t.title, description=t.description, owner=t.owner,
        related_type=t.related_type, related_id=t.related_id, priority=t.priority,
        deadline=t.deadline, status=t.status, version=t.version, metadata=t.metadata.to_dict(),
    )


@router.get("", response_model=list[TaskOut])
def list_tasks(
    related_type: str | None = None,
    related_id: str | None = None,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[TaskOut]:
    svc = kernel.sdk.domains.tasks
    if related_type and related_id:
        return [_out(t) for t in svc.list_for(ctx, related_type, related_id)]
    return [_out(t) for t in svc.list(ctx)]


@router.post("", response_model=TaskOut, status_code=201)
def create_task(
    body: TaskCreate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> TaskOut:
    return _out(kernel.sdk.domains.tasks.create_task(ctx, **body.model_dump()))


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> TaskOut:
    return _out(kernel.sdk.domains.tasks.get(ctx, task_id))


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: str,
    body: TaskUpdate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> TaskOut:
    changes: dict[str, Any] = {k: v for k, v in body.model_dump().items() if v is not None}

    def _mutate(t: Task) -> None:
        for key, value in changes.items():
            setattr(t, key, value)

    return _out(kernel.sdk.domains.tasks.update(ctx, task_id, _mutate))


@router.post("/{task_id}/transition", response_model=TaskOut)
def transition_task(
    task_id: str,
    body: TaskStateChange,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> TaskOut:
    return _out(kernel.sdk.domains.tasks.change_state(ctx, task_id, body.target_state, reason=body.reason))
