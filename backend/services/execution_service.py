"""Execution service — the External AI Control Plane gate.

This is the single doorway through which AMBR triggers external AI agents
(CrewAI) and external workflows (Temporal). It is where governance happens:
before anything is dispatched it enforces, in order,

    1. permission        (can_execute_agents / can_launch_campaigns)
    2. feature flag       (AI_CALLS enabled for this workspace?)
    3. configuration      (ai.enabled, per-run execution limits)

then dispatches to the external client, emits lifecycle events, and writes an
audit record. No agent reasoning happens here — AMBR only governs and tracks.
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.errors import ValidationError, ExternalServiceError
from backend.events.types import EventType
from backend.integrations.crewai.client import (
    AgentDispatchRequest,
    CrewAIClientProtocol,
)
from backend.integrations.temporal.client import (
    TemporalClientProtocol,
    WorkflowStartRequest,
)
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.configuration_service import ConfigurationService
from backend.services.event_service import EventService
from backend.services.feature_flag_service import Feature, FeatureFlagService
from backend.services.permission_service import PermissionService


class ExecutionService:
    def __init__(
        self,
        *,
        crewai: CrewAIClientProtocol,
        temporal: TemporalClientProtocol,
        permissions: PermissionService,
        features: FeatureFlagService,
        config: ConfigurationService,
        events: EventService,
        audit: AuditService,
    ) -> None:
        self._crewai = crewai
        self._temporal = temporal
        self._permissions = permissions
        self._features = features
        self._config = config
        self._events = events
        self._audit = audit

    def execute_agent(
        self, ctx: RequestContext, *, agent_type: str, inputs: dict[str, Any]
    ) -> str:
        """Dispatch an external CrewAI agent execution. Returns the execution id."""
        ctx.require_workspace()
        actor = ctx.require_actor()

        # 1) Authorization.
        self._permissions.require(ctx, Permission.EXECUTE_AGENTS.value)
        # 2) Feature availability.
        self._features.require(ctx, Feature.AI_CALLS)
        # 3) Configuration limits.
        if not self._config.get(ctx, "ai.enabled", True):
            raise ValidationError("AI execution is disabled by configuration")
        limit = int(self._config.get(ctx, "ai.execution_limit_per_run", 50))
        if isinstance(inputs.get("items"), list) and len(inputs["items"]) > limit:
            raise ValidationError(
                f"execution exceeds per-run limit of {limit}",
                details={"limit": limit, "requested": len(inputs["items"])},
            )

        request = AgentDispatchRequest(
            tenant_id=ctx.require_tenant(),
            workspace_id=ctx.require_workspace(),
            agent_type=agent_type,
            inputs=inputs,
            requested_by=actor.id,
            request_id=ctx.request_id,
        )

        self._events.publish(
            ctx, EventType.AGENT_EXECUTION_STARTED.value, {"agent_type": agent_type}
        )
        result = self._crewai.dispatch(request)
        if result.status != "accepted":
            raise ExternalServiceError(
                "CrewAI rejected the dispatch", details={"detail": result.detail}
            )

        self._audit.record(
            ctx, action="agent.executed", target_type="agent", target_id=agent_type,
            new_value={"execution_id": result.execution_id},
        )
        return result.execution_id

    def launch_workflow(
        self, ctx: RequestContext, *, workflow_type: str, inputs: dict[str, Any]
    ) -> str:
        """Start an external Temporal workflow. Returns the workflow id."""
        actor = ctx.require_actor()
        self._permissions.require(ctx, Permission.LAUNCH_CAMPAIGNS.value)
        self._features.require(ctx, Feature.AI_CALLS)

        request = WorkflowStartRequest(
            tenant_id=ctx.require_tenant(),
            workspace_id=ctx.require_workspace(),
            workflow_type=workflow_type,
            inputs=inputs,
            requested_by=actor.id,
            request_id=ctx.request_id,
        )
        handle = self._temporal.start_workflow(request)
        if handle.status != "started":
            raise ExternalServiceError("Temporal rejected the workflow start")

        self._events.publish(
            ctx, EventType.CAMPAIGN_STARTED.value,
            {"workflow_type": workflow_type, "workflow_id": handle.workflow_id},
        )
        self._audit.record(
            ctx, action="campaign.launched", target_type="workflow",
            target_id=handle.workflow_id, new_value={"workflow_type": workflow_type},
        )
        return handle.workflow_id
