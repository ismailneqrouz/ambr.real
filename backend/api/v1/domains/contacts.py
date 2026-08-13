"""Contacts router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.contact_service.models import Contact
from backend.services.contact_service.schemas import ContactCreate, ContactOut, ContactUpdate

router = APIRouter(prefix="/contacts", tags=["contacts"])


def _out(c: Contact) -> ContactOut:
    return ContactOut(
        id=c.id, company_id=c.company_id, name=c.name, role=c.role, title=c.title,
        email=c.email, phone=c.phone, location=c.location, department=c.department,
        decision_power=c.decision_power, influence_level=c.influence_level,
        relationship_strength=c.relationship_strength, social_profiles=c.social_profiles,
        status=c.status, version=c.version, metadata=c.metadata.to_dict(),
    )


@router.get("", response_model=list[ContactOut])
def list_contacts(
    company_id: str | None = None,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[ContactOut]:
    svc = kernel.sdk.domains.contacts
    items = svc.list_for_company(ctx, company_id) if company_id else svc.list(ctx)
    return [_out(c) for c in items]


@router.post("", response_model=ContactOut, status_code=201)
def create_contact(
    body: ContactCreate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> ContactOut:
    return _out(kernel.sdk.domains.contacts.create_contact(ctx, **body.model_dump()))


@router.get("/{contact_id}", response_model=ContactOut)
def get_contact(
    contact_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> ContactOut:
    return _out(kernel.sdk.domains.contacts.get(ctx, contact_id))


@router.patch("/{contact_id}", response_model=ContactOut)
def update_contact(
    contact_id: str,
    body: ContactUpdate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> ContactOut:
    changes: dict[str, Any] = {k: v for k, v in body.model_dump().items() if v is not None}

    def _mutate(c: Contact) -> None:
        for key, value in changes.items():
            setattr(c, key, value)

    return _out(kernel.sdk.domains.contacts.update(ctx, contact_id, _mutate))


@router.delete("/{contact_id}", status_code=204)
def delete_contact(
    contact_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> None:
    kernel.sdk.domains.contacts.delete(ctx, contact_id)
