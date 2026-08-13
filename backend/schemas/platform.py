"""Platform wire schemas: config, features, sessions, execution, audit."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# --- configuration -----------------------------------------------------------

class ConfigSetRequest(BaseModel):
    scope: str = Field(pattern=r"^(global|tenant|workspace|user)$")
    key: str
    value: Any


class ConfigOut(BaseModel):
    effective: dict[str, Any]


# --- feature flags -----------------------------------------------------------

class FeatureOverrideRequest(BaseModel):
    feature: str
    workspace_id: str
    enabled: bool


class FeatureStateOut(BaseModel):
    feature: str
    enabled: bool


# --- sessions ----------------------------------------------------------------

class StartSessionRequest(BaseModel):
    kind: str = "web"


class SessionOut(BaseModel):
    id: str
    user_id: Optional[str]
    status: str
    kind: str
    last_activity: datetime


# --- execution (external AI control plane) -----------------------------------

class ExecuteAgentRequest(BaseModel):
    agent_type: str
    inputs: dict[str, Any] = Field(default_factory=dict)


class ExecuteAgentResponse(BaseModel):
    execution_id: str


class LaunchWorkflowRequest(BaseModel):
    workflow_type: str
    inputs: dict[str, Any] = Field(default_factory=dict)


class LaunchWorkflowResponse(BaseModel):
    workflow_id: str


# --- audit -------------------------------------------------------------------

class AuditRecordOut(BaseModel):
    id: str
    action: str
    actor_id: Optional[str]
    timestamp: datetime
    target_type: Optional[str]
    target_id: Optional[str]
    reason: Optional[str]
