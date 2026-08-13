"""Policy Engine.

Every execution must satisfy policy before it is dispatched. The engine is a pure
evaluator: the gateway gathers the facts (agent, requested tools, model, budget
and rate results, permissions on the context) and the engine returns an
allow/deny decision with the list of violations. Keeping it pure makes policy
independently testable and lets the gateway decide how to react (reject, or route
to approval).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from backend.ai_control_plane.agent_registry.models import AgentDefinition
from backend.ai_control_plane.tool_registry.models import ToolDefinition
from backend.core.context import RequestContext


@dataclass
class PolicyDecision:
    allowed: bool
    violations: list[str] = field(default_factory=list)
    requires_approval: bool = False

    @classmethod
    def allow(cls, *, requires_approval: bool = False) -> "PolicyDecision":
        return cls(allowed=True, requires_approval=requires_approval)


class PolicyEngine:
    def evaluate(
        self,
        ctx: RequestContext,
        *,
        agent: AgentDefinition,
        requested_tools: list[ToolDefinition],
        requested_model: str,
        allowed_models: list[str],
        budget_ok: bool,
        rate_ok: bool,
        agent_usable: bool,
    ) -> PolicyDecision:
        violations: list[str] = []

        # Workspace / agent availability.
        if not agent_usable:
            violations.append("agent is not usable in this workspace (status/health/scope)")

        # Permission: the actor must hold every permission the agent requires.
        for perm in agent.required_permissions:
            if not ctx.has_permission(perm):
                violations.append(f"missing required permission: {perm}")

        # Tools must all be declared allowed for this agent and be active.
        allowed_tool_ids = set(agent.allowed_tools)
        for tool in requested_tools:
            if allowed_tool_ids and tool.id not in allowed_tool_ids and tool.name not in allowed_tool_ids:
                violations.append(f"tool not allowed for agent: {tool.name}")

        # Model allow-list (empty allow-list means "any").
        if allowed_models and requested_model and requested_model not in allowed_models:
            violations.append(f"model not permitted: {requested_model}")

        # Budget & rate.
        if not budget_ok:
            violations.append("budget exceeded for this workspace")
        if not rate_ok:
            violations.append("rate/concurrency limit reached")

        if violations:
            return PolicyDecision(allowed=False, violations=violations)
        return PolicyDecision.allow(requires_approval=agent.requires_approval)
