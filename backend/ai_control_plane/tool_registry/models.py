"""Tool definition model."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from backend.models.base import TenantScopedEntity


class ToolStatus(str, Enum):
    ACTIVE = "active"
    DISABLED = "disabled"
    DEPRECATED = "deprecated"


class ToolHealth(str, Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    OFFLINE = "offline"


@dataclass
class ToolDefinition(TenantScopedEntity):
    name: str = ""
    provider: str = ""               # "google", "twilio", "openai", "internal_sdk", ...
    version: str = "1.0.0"
    authentication: str = "none"     # "none" | "oauth" | "api_key" | "service_account"
    scopes: list[str] = field(default_factory=list)
    required_permissions: list[str] = field(default_factory=list)
    rate_limit_per_minute: int = 60
    health: ToolHealth = ToolHealth.HEALTHY
    latency_ms_p95: int = 200
    owner: Optional[str] = None
    status: ToolStatus = ToolStatus.ACTIVE
    # Cost signal per invocation, in USD (0 for free/internal tools).
    unit_cost_usd: float = 0.0
