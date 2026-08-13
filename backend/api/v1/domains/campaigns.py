"""Campaigns router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.campaign_service.models import Campaign
from backend.services.campaign_service.schemas import (
    CampaignCreate,
    CampaignOut,
    CampaignUpdate,
)

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


def _out(c: Campaign) -> CampaignOut:
    return CampaignOut(
        id=c.id, name=c.name, type=c.type, owner=c.owner, status=c.status,
        channels=c.channels, lead_ids=c.lead_ids, objectives=c.objectives,
        metrics=c.metrics, version=c.version, metadata=c.metadata.to_dict(),
    )


@router.get("", response_model=list[CampaignOut])
def list_campaigns(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[CampaignOut]:
    return [_out(c) for c in kernel.sdk.domains.campaigns.list(ctx)]


@router.post("", response_model=CampaignOut, status_code=201)
def create_campaign(
    body: CampaignCreate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CampaignOut:
    return _out(kernel.sdk.domains.campaigns.create_campaign(ctx, **body.model_dump()))


@router.get("/{campaign_id}", response_model=CampaignOut)
def get_campaign(
    campaign_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CampaignOut:
    return _out(kernel.sdk.domains.campaigns.get(ctx, campaign_id))


@router.patch("/{campaign_id}", response_model=CampaignOut)
def update_campaign(
    campaign_id: str,
    body: CampaignUpdate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CampaignOut:
    changes: dict[str, Any] = {k: v for k, v in body.model_dump().items() if v is not None}

    def _mutate(c: Campaign) -> None:
        for key, value in changes.items():
            setattr(c, key, value)

    return _out(kernel.sdk.domains.campaigns.update(ctx, campaign_id, _mutate))


@router.post("/{campaign_id}/start", response_model=CampaignOut)
def start_campaign(
    campaign_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CampaignOut:
    return _out(kernel.sdk.domains.campaigns.start(ctx, campaign_id))


@router.post("/{campaign_id}/complete", response_model=CampaignOut)
def complete_campaign(
    campaign_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CampaignOut:
    return _out(kernel.sdk.domains.campaigns.complete(ctx, campaign_id))
