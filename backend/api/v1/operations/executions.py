"""Business executions router (Parts 1, 14, 15, 16, 17)."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.execution_os.models import ExecutionPriority, TriggerType

router = APIRouter(prefix="/executions", tags=["operations-executions"])


class CreateExecution(BaseModel):
    execution_type: str
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    inputs: dict[str, Any] = Field(default_factory=dict)
    priority: str = "normal"
    depends_on: list[str] = Field(default_factory=list)
    requires_approval: bool = False
    idempotency_key: Optional[str] = None


def _detail(e) -> dict[str, Any]:
    d = e.to_summary()
    d["inputs"] = e.inputs
    d["result"] = e.result
    d["error"] = e.error
    return d


@router.get("")
def list_executions(
    active: bool = False,
    status: Optional[str] = None,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    x = kernel.sdk.exec_os.executions
    if active:
        return [e.to_summary() for e in x.list_active(ctx)]
    from backend.execution_os.models import ExecutionStatus

    items = x.list(ctx, status=ExecutionStatus(status)) if status else x.list(ctx)
    return [e.to_summary() for e in items]


@router.post("", status_code=202)
def create_execution(
    body: CreateExecution,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    execution = kernel.sdk.exec_os.executions.create(
        ctx,
        execution_type=body.execution_type,
        entity_type=body.entity_type,
        entity_id=body.entity_id,
        inputs=body.inputs,
        priority=ExecutionPriority(body.priority),
        trigger=TriggerType.API,
        depends_on=body.depends_on,
        requires_approval=body.requires_approval,
        idempotency_key=body.idempotency_key,
    )
    return _detail(execution)


@router.get("/search")
def search(
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    execution_type: Optional[str] = None,
    status: Optional[str] = None,
    has_error: Optional[bool] = None,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    results = kernel.sdk.exec_os.executions.search(
        ctx, entity_type=entity_type, entity_id=entity_id, execution_type=execution_type,
        status=status, has_error=has_error,
    )
    return [e.to_summary() for e in results]


@router.post("/recover")
def recover(
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    recovered = kernel.sdk.exec_os.executions.recover(ctx)
    return {"recovered": [e.id for e in recovered]}


@router.get("/{execution_id}")
def get_execution(
    execution_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> dict:
    return _detail(kernel.sdk.exec_os.executions.get(ctx, execution_id))


@router.get("/{execution_id}/history")
def history(
    execution_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return [h.to_dict() for h in kernel.sdk.exec_os.executions.history(ctx, execution_id)]


@router.get("/{execution_id}/snapshots")
def snapshots(
    execution_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return [s.to_dict() for s in kernel.sdk.exec_os.executions.snapshots(ctx, execution_id)]


def _action(action: str):
    def handler(
        execution_id: str,
        ctx: RequestContext = Depends(get_workspace_context),
        kernel: Kernel = Depends(get_kernel),
    ) -> dict:
        method = getattr(kernel.sdk.exec_os.executions, action)
        return _detail(method(ctx, execution_id))

    return handler


router.add_api_route("/{execution_id}/pause", _action("pause"), methods=["POST"])
router.add_api_route("/{execution_id}/resume", _action("resume"), methods=["POST"])
router.add_api_route("/{execution_id}/cancel", _action("cancel"), methods=["POST"])
router.add_api_route("/{execution_id}/retry", _action("retry"), methods=["POST"])
router.add_api_route("/{execution_id}/archive", _action("archive"), methods=["POST"])
