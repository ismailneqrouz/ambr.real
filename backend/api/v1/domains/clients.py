"""Clients router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.services.client_service.models import Client
from backend.services.client_service.schemas import (
    ClientCreate,
    ClientOut,
    ClientStatusChange,
    ClientUpdate,
)

router = APIRouter(prefix="/clients", tags=["clients"])


def _out(c: Client) -> ClientOut:
    return ClientOut(
        id=c.id, company_id=c.company_id, name=c.name, industry=c.industry,
        account_owner=c.account_owner, status=c.status, health_score=c.health_score,
        version=c.version, metadata=c.metadata.to_dict(),
    )


@router.get("", response_model=list[ClientOut])
def list_clients(
    ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)
) -> list[ClientOut]:
    return [_out(c) for c in kernel.sdk.domains.clients.list(ctx)]


@router.post("", response_model=ClientOut, status_code=201)
def create_client(
    body: ClientCreate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> ClientOut:
    return _out(kernel.sdk.domains.clients.create_client(ctx, **body.model_dump()))


@router.get("/{client_id}", response_model=ClientOut)
def get_client(
    client_id: str,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> ClientOut:
    return _out(kernel.sdk.domains.clients.get(ctx, client_id))


@router.patch("/{client_id}", response_model=ClientOut)
def update_client(
    client_id: str,
    body: ClientUpdate,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> ClientOut:
    changes: dict[str, Any] = {k: v for k, v in body.model_dump().items() if v is not None}

    def _mutate(c: Client) -> None:
        for key, value in changes.items():
            setattr(c, key, value)

    return _out(kernel.sdk.domains.clients.update(ctx, client_id, _mutate))


@router.post("/{client_id}/status", response_model=ClientOut)
def change_status(
    client_id: str,
    body: ClientStatusChange,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> ClientOut:
    return _out(kernel.sdk.domains.clients.change_state(ctx, client_id, body.target_status, reason=body.reason))
