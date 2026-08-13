"""Deals router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.deal_service.models import Deal
from backend.services.deal_service.schemas import DealCreate, DealOut, DealStageChange, DealUpdate

router = APIRouter(prefix="/deals", tags=["deals"])


def _out(d: Deal) -> DealOut:
    return DealOut(
        id=d.id, company_id=d.company_id, lead_id=d.lead_id, owner=d.owner, stage=d.stage,
        value=d.value, currency=d.currency, probability=d.probability,
        expected_close_date=d.expected_close_date, version=d.version, metadata=d.metadata.to_dict(),
    )


@router.get("", response_model=list[DealOut])
def list_deals(
    open_only: bool = False,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[DealOut]:
    svc = kernel.sdk.domains.deals
    return [_out(d) for d in (svc.pipeline(ctx) if open_only else svc.list(ctx))]


@router.post("", response_model=DealOut, status_code=201)
def create_deal(
    body: DealCreate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> DealOut:
    return _out(kernel.sdk.domains.deals.create_deal(ctx, **body.model_dump()))


@router.get("/{deal_id}", response_model=DealOut)
def get_deal(
    deal_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> DealOut:
    return _out(kernel.sdk.domains.deals.get(ctx, deal_id))


@router.patch("/{deal_id}", response_model=DealOut)
def update_deal(
    deal_id: str,
    body: DealUpdate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> DealOut:
    changes: dict[str, Any] = {k: v for k, v in body.model_dump().items() if v is not None}

    def _mutate(d: Deal) -> None:
        for key, value in changes.items():
            setattr(d, key, value)

    return _out(kernel.sdk.domains.deals.update(ctx, deal_id, _mutate))


@router.post("/{deal_id}/stage", response_model=DealOut)
def change_stage(
    deal_id: str,
    body: DealStageChange,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> DealOut:
    return _out(kernel.sdk.domains.deals.change_stage(ctx, deal_id, body.target_stage, reason=body.reason))


@router.delete("/{deal_id}", status_code=204)
def delete_deal(
    deal_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> None:
    kernel.sdk.domains.deals.delete(ctx, deal_id)
