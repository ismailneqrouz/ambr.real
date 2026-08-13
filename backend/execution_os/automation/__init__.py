"""Automation subsystem (Parts 3–6, 20).

The Automation Engine decides WHEN / WHAT / WHY to execute — it does not execute
(Temporal) and does not reason (CrewAI). A trigger fires, a rule is evaluated, and
matching automations materialize into a chain of business executions through the
Execution Manager.

* `rule_engine`      — reusable AND/OR/NOT/nested boolean rules (Part 6)
* `trigger_engine`   — event/schedule/manual/webhook trigger matching (Part 5)
* `models`           — Automation, AutomationStep, and visual-builder Node/Edge (Parts 3, 4)
* `automation_engine`— evaluates + runs automations into executions (Part 3)
* `templates`        — reusable automation templates (Part 20)
* `registry`         — automation CRUD (repo + service)
"""

from backend.execution_os.automation.automation_engine import AutomationEngine
from backend.execution_os.automation.models import (
    Automation,
    AutomationEdge,
    AutomationNode,
    AutomationStep,
    TriggerSpec,
)
from backend.execution_os.automation.registry import (
    AutomationRegistry,
    InMemoryAutomationRepository,
)
from backend.execution_os.automation.rule_engine import RuleEngine
from backend.execution_os.automation.trigger_engine import TriggerEngine

__all__ = [
    "RuleEngine",
    "TriggerEngine",
    "Automation",
    "AutomationStep",
    "AutomationNode",
    "AutomationEdge",
    "TriggerSpec",
    "AutomationEngine",
    "AutomationRegistry",
    "InMemoryAutomationRepository",
]
