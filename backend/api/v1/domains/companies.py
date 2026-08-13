"""Companies router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.company_service.models import Company
from backend.services.company_service.schemas import CompanyCreate, CompanyOut, CompanyUpdate

router = APIRouter(prefix="/companies", tags=["companies"])


def _out(c: Company) -> CompanyOut:
    return CompanyOut(
        id=c.id, name=c.name, domain=c.domain, industry=c.industry, size=c.size,
        country=c.country, location=c.location, revenue_range=c.revenue_range,
        employees=c.employees, website=c.website, description=c.description,
        market_segment=c.market_segment, business_model=c.business_model,
        growth_stage=c.growth_stage, technology_stack=c.technology_stack,
        status=c.status, version=c.version, metadata=c.metadata.to_dict(),
    )


@router.get("", response_model=list[CompanyOut])
def list_companies(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[CompanyOut]:
    return [_out(c) for c in kernel.sdk.domains.companies.list(ctx)]


@router.post("", response_model=CompanyOut, status_code=201)
def create_company(
    body: CompanyCreate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CompanyOut:
    return _out(kernel.sdk.domains.companies.create_company(ctx, **body.model_dump()))


@router.get("/{company_id}", response_model=CompanyOut)
def get_company(
    company_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CompanyOut:
    return _out(kernel.sdk.domains.companies.get(ctx, company_id))


@router.patch("/{company_id}", response_model=CompanyOut)
def update_company(
    company_id: str,
    body: CompanyUpdate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CompanyOut:
    changes: dict[str, Any] = {k: v for k, v in body.model_dump().items() if v is not None}

    def _mutate(c: Company) -> None:
        for key, value in changes.items():
            setattr(c, key, value)

    return _out(kernel.sdk.domains.companies.update(ctx, company_id, _mutate))


@router.post("/{company_id}/enrich", response_model=CompanyOut)
def enrich_company(
    company_id: str,
    enrichment: dict[str, Any],
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> CompanyOut:
    return _out(kernel.sdk.domains.companies.enrich(ctx, company_id, enrichment))


@router.delete("/{company_id}", status_code=204)
def delete_company(
    company_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> None:
    kernel.sdk.domains.companies.delete(ctx, company_id)
