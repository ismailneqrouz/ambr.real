"""Automation models (Parts 3, 4, 20).

`Automation` = a trigger + an optional condition (rule) + an ordered list of
steps, where each step becomes a business execution. The `AutomationNode` /
`AutomationEdge` graph is the data model the future drag-and-drop visual builder
renders and edits; `steps` is the linear runtime form the engine executes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from backend.models.base import TenantScopedEntity


class TriggerKind(str, Enum):
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    EVENT = "event"
    API = "api"
    WEBHOOK = "webhook"


@dataclass
class TriggerSpec:
    kind: TriggerKind = TriggerKind.MANUAL
    event_type: Optional[str] = None       # for EVENT triggers, e.g. "lead.created"
    cron: Optional[str] = None             # for SCHEDULED
    interval_seconds: Optional[int] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value, "event_type": self.event_type,
            "cron": self.cron, "interval_seconds": self.interval_seconds,
        }


@dataclass
class AutomationStep:
    execution_type: str
    inputs: dict[str, Any] = field(default_factory=dict)
    requires_approval: bool = False
    # If True, this step depends on the previous step completing (sequential).
    depends_on_previous: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "execution_type": self.execution_type, "inputs": self.inputs,
            "requires_approval": self.requires_approval, "depends_on_previous": self.depends_on_previous,
        }


# --- visual builder graph (Part 4) -------------------------------------------

@dataclass
class AutomationNode:
    id: str
    kind: str                # "trigger" | "condition" | "action" | "approval" | "delay"
    label: str = ""
    config: dict[str, Any] = field(default_factory=dict)


@dataclass
class AutomationEdge:
    from_node: str
    to_node: str
    condition: Optional[str] = None   # optional branch label ("yes"/"no")


@dataclass
class Automation(TenantScopedEntity):
    name: str = ""
    description: str = ""
    trigger: TriggerSpec = field(default_factory=TriggerSpec)
    condition: Optional[dict[str, Any]] = None   # rule tree (RuleEngine)
    steps: list[AutomationStep] = field(default_factory=list)
    enabled: bool = True
    # Visual-builder representation (optional; kept in sync with `steps`).
    nodes: list[AutomationNode] = field(default_factory=list)
    edges: list[AutomationEdge] = field(default_factory=list)
    template_key: Optional[str] = None
    run_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.name, "description": self.description,
            "trigger": self.trigger.to_dict(), "condition": self.condition,
            "steps": [s.to_dict() for s in self.steps], "enabled": self.enabled,
            "template_key": self.template_key, "run_count": self.run_count,
            "created_by": self.created_by, "created_at": self.created_at.isoformat(),
        }
