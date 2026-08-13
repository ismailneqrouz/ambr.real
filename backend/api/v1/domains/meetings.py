"""Meetings router."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.meeting_service.models import Meeting
from backend.services.meeting_service.schemas import MeetingCreate, MeetingOut, MeetingStateChange

router = APIRouter(prefix="/meetings", tags=["meetings"])


def _out(m: Meeting) -> MeetingOut:
    return MeetingOut(
        id=m.id, title=m.title, participants=m.participants, company_id=m.company_id,
        lead_id=m.lead_id, deal_id=m.deal_id, scheduled_at=m.scheduled_at,
        duration_minutes=m.duration_minutes, notes=m.notes, status=m.status,
        version=m.version, metadata=m.metadata.to_dict(),
    )


@router.get("", response_model=list[MeetingOut])
def list_meetings(
    lead_id: str | None = None,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[MeetingOut]:
    svc = kernel.sdk.domains.meetings
    items = svc.list_for_lead(ctx, lead_id) if lead_id else svc.list(ctx)
    return [_out(m) for m in items]


@router.post("", response_model=MeetingOut, status_code=201)
def book_meeting(
    body: MeetingCreate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> MeetingOut:
    return _out(kernel.sdk.domains.meetings.book(ctx, **body.model_dump()))


@router.get("/{meeting_id}", response_model=MeetingOut)
def get_meeting(
    meeting_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> MeetingOut:
    return _out(kernel.sdk.domains.meetings.get(ctx, meeting_id))


@router.post("/{meeting_id}/transition", response_model=MeetingOut)
def transition_meeting(
    meeting_id: str,
    body: MeetingStateChange,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> MeetingOut:
    return _out(kernel.sdk.domains.meetings.change_state(ctx, meeting_id, body.target_state, reason=body.reason))
