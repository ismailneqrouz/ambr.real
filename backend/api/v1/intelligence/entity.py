"""Per-entity intelligence router: scores, profiles, predictions, recommendations,
buying committee, signals (Parts 6, 7, 8, 12, 13, 17)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.api.dependencies import get_kernel, get_workspace_context
from backend.bootstrap import Kernel
from backend.core.context import RequestContext

router = APIRouter(tags=["intelligence-entity"])


@router.get("/{subject_type}/{subject_id}/signals")
def signals(subject_type: str, subject_id: str, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> list[dict]:
    return [s.to_dict() for s in kernel.sdk.intel.signals.for_subject(ctx, subject_type, subject_id)]


@router.get("/{subject_type}/{subject_id}/scores")
def scores(subject_type: str, subject_id: str, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> list[dict]:
    return [s.to_dict() for s in kernel.sdk.intel.scores.list(ctx, subject_type, subject_id)]


class ScoreBody(BaseModel):
    name: str
    raw_value: float
    confidence: float = 0.8
    source: str = "ai"
    calculation_source: str = ""


@router.put("/{subject_type}/{subject_id}/scores")
def put_score(subject_type: str, subject_id: str, body: ScoreBody, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.intel.scores.put(ctx, subject_type=subject_type, subject_id=subject_id, **body.model_dump()).to_dict()


@router.get("/{subject_type}/{subject_id}/profiles")
def profiles(subject_type: str, subject_id: str, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.intel.profiles.all(ctx, subject_type, subject_id)


class ProfileBody(BaseModel):
    profile_type: str
    data: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0.75
    source: str = "ai"


@router.put("/{subject_type}/{subject_id}/profiles")
def put_profile(subject_type: str, subject_id: str, body: ProfileBody, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.intel.profiles.put(ctx, subject_type=subject_type, subject_id=subject_id, **body.model_dump()).to_dict()


@router.get("/{subject_type}/{subject_id}/predictions")
def predictions(subject_type: str, subject_id: str, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.intel.predictions.all(ctx, subject_type, subject_id)


@router.get("/{subject_type}/{subject_id}/recommendations")
def recommendations(subject_type: str, subject_id: str, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.intel.recommendations.get(ctx, subject_type, subject_id)


@router.get("/{subject_type}/{subject_id}/buying-committee")
def buying_committee(subject_type: str, subject_id: str, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.intel.buying_committee.get(ctx, subject_type, subject_id)


class CommitteeMemberBody(BaseModel):
    contact_id: str
    role: str
    name: str = ""
    influence: float = 0.5
    authority: float = 0.5
    confidence: float = 0.6
    known: bool = True


@router.put("/{subject_type}/{subject_id}/buying-committee/members")
def upsert_member(subject_type: str, subject_id: str, body: CommitteeMemberBody, ctx: RequestContext = Depends(get_workspace_context), kernel: Kernel = Depends(get_kernel)) -> dict:
    return kernel.sdk.intel.buying_committee.upsert_member(ctx, subject_type=subject_type, subject_id=subject_id, **body.model_dump())
