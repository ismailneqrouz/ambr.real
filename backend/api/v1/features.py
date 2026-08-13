"""Feature flag endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext
from backend.schemas.platform import FeatureOverrideRequest, FeatureStateOut
from backend.security.permissions import Permission
from backend.services.feature_flag_service import Feature

router = APIRouter(prefix="/features", tags=["features"])


@router.get("", response_model=list[FeatureStateOut])
def list_features(
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> list[FeatureStateOut]:
    return [
        FeatureStateOut(feature=f.value, enabled=kernel.sdk.features.is_enabled(ctx, f))
        for f in Feature
    ]


@router.put("/override", status_code=204)
def set_override(
    body: FeatureOverrideRequest,
    ctx: RequestContext = Depends(get_workspace_context),
    kernel: Kernel = Depends(get_kernel),
) -> None:
    kernel.sdk.permissions.require(ctx, Permission.MANAGE_FEATURE_FLAGS.value)
    kernel.sdk.features.set_workspace_override(
        ctx, Feature(body.feature), workspace_id=body.workspace_id, enabled=body.enabled
    )
