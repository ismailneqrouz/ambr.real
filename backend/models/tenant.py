"""Tenant model — the customer organization / top-level isolation boundary."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from backend.models.base import Entity


class TenantStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    TRIAL = "trial"
    CHURNED = "churned"


@dataclass
class Tenant(Entity):
    """The root isolation unit. Everything else hangs off a tenant_id.

    A tenant is *not* itself tenant-scoped (it has no parent), so it extends
    `Entity` rather than `TenantScopedEntity`.
    """

    name: str = ""
    slug: str = ""  # url-safe unique handle, e.g. "acme"
    status: TenantStatus = TenantStatus.TRIAL
    # Plan/entitlement metadata drives feature flags and config defaults.
    plan: str = "trial"
    settings: dict[str, Any] = field(default_factory=dict)
