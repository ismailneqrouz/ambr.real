"""Secrets router (Part 11).

Metadata in, metadata out. The plaintext value is accepted on write and encrypted
server-side; it is NEVER returned — reads yield only redacted metadata (name,
provider, scope, last-4 hint). There is deliberately no reveal endpoint: only
trusted server-side callers (the integration platform) decrypt, via the SDK.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_authenticated_context, get_kernel
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.platform.secrets.service import SecretScope

router = APIRouter(prefix="/secrets", tags=["admin-secrets"])


class SecretBody(BaseModel):
    name: str = Field(min_length=1)
    value: str = Field(min_length=1)
    provider: str = ""
    scope: str = "workspace"


@router.get("")
def list_secrets(ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)) -> list[dict]:
    return kernel.sdk.platform.secrets.list(ctx)


@router.put("", status_code=201)
def put_secret(body: SecretBody, ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    record = kernel.sdk.platform.secrets.put(
        ctx, name=body.name, value=body.value, provider=body.provider, scope=SecretScope(body.scope)
    )
    return record.to_metadata()


@router.delete("/{name}", status_code=204)
def delete_secret(name: str, ctx: RequestContext = Depends(get_authenticated_context), kernel: Kernel = Depends(get_kernel)) -> None:
    kernel.sdk.platform.secrets.delete(ctx, name)
