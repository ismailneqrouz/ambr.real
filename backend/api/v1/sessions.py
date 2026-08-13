"""Session endpoints — start, fetch, close isolated sessions."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.schemas.platform import SessionOut, StartSessionRequest

router = APIRouter(prefix="/sessions", tags=["sessions"])


def _out(s) -> SessionOut:
    return SessionOut(
        id=s.id, user_id=s.user_id, status=s.status.value, kind=s.kind, last_activity=s.last_activity
    )


@router.post("", response_model=SessionOut, status_code=201)
def start_session(
    body: StartSessionRequest,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> SessionOut:
    return _out(kernel.sdk.sessions.start(ctx, kind=body.kind))


@router.get("/{session_id}", response_model=SessionOut)
def get_session(
    session_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> SessionOut:
    return _out(kernel.sdk.sessions.get(ctx, session_id))


@router.delete("/{session_id}", status_code=204)
def close_session(
    session_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> None:
    kernel.sdk.sessions.close(ctx, session_id)
