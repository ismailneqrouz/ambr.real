"""Configuration endpoints — read effective config, set overrides."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.schemas.platform import ConfigOut, ConfigSetRequest
from backend.security.permissions import Permission
from backend.services.configuration_service import ConfigScope

router = APIRouter(prefix="/config", tags=["configuration"])


@router.get("", response_model=ConfigOut)
def get_config(
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> ConfigOut:
    return ConfigOut(effective=kernel.sdk.config.effective(ctx))


@router.put("", status_code=204)
def set_config(
    body: ConfigSetRequest,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> None:
    # Workspace-scoped context (needed for workspace/user overrides), then gate.
    kernel.sdk.permissions.require(ctx, Permission.CHANGE_SETTINGS.value)
    kernel.sdk.config.set(ctx, scope=ConfigScope(body.scope), key=body.key, value=body.value)
