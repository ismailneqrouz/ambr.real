"""Communications router."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.communication_service.models import Communication, CommunicationDirection
from backend.services.communication_service.schemas import CommunicationCreate, CommunicationOut

router = APIRouter(prefix="/communications", tags=["communications"])


def _out(c: Communication) -> CommunicationOut:
    return CommunicationOut(
        id=c.id, type=c.type, direction=c.direction, sender=c.sender, receiver=c.receiver,
        lead_id=c.lead_id, company_id=c.company_id, contact_id=c.contact_id, subject=c.subject,
        content=c.content, duration_seconds=c.duration_seconds, status=c.status,
        version=c.version, metadata=c.metadata.to_dict(),
    )


@router.get("", response_model=list[CommunicationOut])
def list_communications(
    lead_id: str | None = None,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[CommunicationOut]:
    svc = kernel.sdk.domains.communications
    items = svc.list_for_lead(ctx, lead_id) if lead_id else svc.list(ctx)
    return [_out(c) for c in items]


@router.post("", response_model=CommunicationOut, status_code=201)
def log_communication(
    body: CommunicationCreate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CommunicationOut:
    svc = kernel.sdk.domains.communications
    fields = body.model_dump()
    direction = fields.pop("direction", CommunicationDirection.OUTBOUND)
    if direction == CommunicationDirection.INBOUND:
        return _out(svc.log_inbound(ctx, **fields))
    return _out(svc.log_outbound(ctx, **fields))


@router.get("/{comm_id}", response_model=CommunicationOut)
def get_communication(
    comm_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CommunicationOut:
    return _out(kernel.sdk.domains.communications.get(ctx, comm_id))
