"""Notification Center router (Part 13)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/notifications", tags=["operations-notifications"])


@router.get("")
def list_notifications(
    unread_only: bool = False,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[dict]:
    return [n.to_dict() for n in kernel.sdk.exec_os.notifications.list(ctx, unread_only=unread_only)]


@router.post("/{notification_id}/read", status_code=204)
def mark_read(
    notification_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> None:
    kernel.sdk.exec_os.notifications.mark_read(ctx, notification_id)
