"""Agent definition model.

An `AgentDefinition` is pure metadata describing an external CrewAI agent. It is
tenant-scoped (each customer registers the agents available to them) but not
workspace-scoped — a `workspace_scope` field controls which workspaces may use it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from backend.models.base import TenantScopedEntity


class AgentStatus(str, Enum):
    ACTIVE = "active"
    DISABLED = "disabled"
    DEPRECATED = "deprecated"
    DRAFT = "draft"


class AgentHealth(str, Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    OFFLINE = "offline"


@dataclass
class ExecutionLimits:
    max_executions_per_day: int = 1000
    max_concurrency: int = 5
    timeout_seconds: int = 300
    max_retries: int = 3


@dataclass
class AgentDefinition(TenantScopedEntity):
    name: str = ""
    version: str = "1.0.0"
    provider: str = "crewai"
    workflow_name: str = ""          # the Temporal workflow that runs this agent
    description: str = ""
    capabilities: list[str] = field(default_factory=list)
    required_context: list[str] = field(default_factory=list)  # context keys the agent needs
    allowed_tools: list[str] = field(default_factory=list)     # tool ids from the Tool Registry
    required_permissions: list[str] = field(default_factory=list)
    memory_access: str = "read"      # "none" | "read" | "read_write"
    limits: ExecutionLimits = field(default_factory=ExecutionLimits)
    priority: int = 5                # 1 (highest) .. 10 (lowest)
    supported_languages: list[str] = field(default_factory=lambda: ["en"])
    health: AgentHealth = AgentHealth.HEALTHY
    owner: Optional[str] = None      # user id
    # Which workspaces may use this agent; empty = all workspaces in the tenant.
    workspace_scope: list[str] = field(default_factory=list)
    status: AgentStatus = AgentStatus.ACTIVE
    tags: list[str] = field(default_factory=list)
    # Whether an execution of this agent requires human approval before dispatch.
    requires_approval: bool = False
