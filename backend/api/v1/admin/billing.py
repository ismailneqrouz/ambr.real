"""Billing router (Part 16)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.api.dependencies import get_authenticated_context, get_kernel
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(prefix="/billing", tags=["admin-billing"])


class PlanBody(BaseModel):
    plan: str


@router.get("/subscription")
def subscription(ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.billing.subscription(ctx)


@router.put("/subscription")
def set_plan(body: PlanBody, ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.billing.set_plan(ctx, body.plan)


@router.get("/usage")
def usage(ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.billing.usage(ctx)


@router.get("/invoice")
def invoice(ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.billing.invoice(ctx)
