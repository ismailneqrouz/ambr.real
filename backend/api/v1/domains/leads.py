"""Leads router — the core sales object."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.lead_service.models import Lead
from backend.services.lead_service.schemas import (
    LeadCreate,
    LeadOut,
    LeadStateChange,
    LeadUpdate,
    ScoreUpdate,
)

router = APIRouter(prefix="/leads", tags=["leads"])


def _out(l: Lead) -> LeadOut:
    return LeadOut(
        id=l.id, company_id=l.company_id, contact_id=l.contact_id, source=l.source,
        owner=l.owner, status=l.status, priority=l.priority, lead_score=l.lead_score,
        intent_score=l.intent_score, fit_score=l.fit_score, engagement_score=l.engagement_score,
        version=l.version, metadata=l.metadata.to_dict(),
    )


@router.get("", response_model=list[LeadOut])
def list_leads(
    company_id: str | None = None,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[LeadOut]:
    svc = kernel.sdk.domains.leads
    items = svc.list_for_company(ctx, company_id) if company_id else svc.list(ctx)
    return [_out(l) for l in items]


@router.post("", response_model=LeadOut, status_code=201)
def create_lead(
    body: LeadCreate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> LeadOut:
    return _out(kernel.sdk.domains.leads.create_lead(ctx, **body.model_dump()))


@router.get("/{lead_id}", response_model=LeadOut)
def get_lead(
    lead_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> LeadOut:
    return _out(kernel.sdk.domains.leads.get(ctx, lead_id))


@router.patch("/{lead_id}", response_model=LeadOut)
def update_lead(
    lead_id: str,
    body: LeadUpdate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> LeadOut:
    changes: dict[str, Any] = {k: v for k, v in body.model_dump().items() if v is not None}

    def _mutate(l: Lead) -> None:
        for key, value in changes.items():
            setattr(l, key, value)

    return _out(kernel.sdk.domains.leads.update(ctx, lead_id, _mutate))


@router.post("/{lead_id}/transition", response_model=LeadOut)
def transition_lead(
    lead_id: str,
    body: LeadStateChange,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> LeadOut:
    return _out(kernel.sdk.domains.leads.change_state(ctx, lead_id, body.target_state, reason=body.reason))


@router.post("/{lead_id}/scores", response_model=LeadOut)
def apply_scores(
    lead_id: str,
    body: ScoreUpdate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> LeadOut:
    scores = {k: v for k, v in body.model_dump().items() if k != "source"}
    return _out(kernel.sdk.domains.leads.apply_scores(ctx, lead_id, scores, source=body.source))


@router.delete("/{lead_id}", status_code=204)
def delete_lead(
    lead_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> None:
    kernel.sdk.domains.leads.delete(ctx, lead_id)
