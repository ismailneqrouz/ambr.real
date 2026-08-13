"""Agent Execution Gateway.

The single entry point for every AI execution. No frontend calls CrewAI or
Temporal directly — everything passes through this pipeline:

    permission → budget → context → firewall → tools → agent → policy →
    [approval] → Temporal workflow → CrewAI → result validation → store →
    events → realtime → response

The gateway itself contains NO business reasoning. It gathers facts, enforces
policy, dispatches to the external systems via connectors, validates what comes
back, and records everything. If any gate fails, the execution never reaches
CrewAI.
"""

from __future__ import annotations

import time
from typing import Any, Optional

from backend.ai_control_plane.agent_registry.service import AgentRegistry
from backend.ai_control_plane.approval.approval_engine import ApprovalEngine
from backend.ai_control_plane.connectors.crewai_connector import CrewAIConnector
from backend.ai_control_plane.connectors.temporal_connector import TemporalConnector
from backend.ai_control_plane.context_firewall.firewall import ContextFirewall
from backend.ai_control_plane.cost.cost_service import CostService
from backend.ai_control_plane.events import ControlPlaneEvents
from backend.ai_control_plane.execution.models import (
    CostBreakdown,
    Execution,
    ExecutionStatus,
    Telemetry,
    TokenUsage,
)
from backend.ai_control_plane.execution.package import (
    AIExecutionPackage,
    Budget,
    ExecutionMetadata,
    ExecutionPolicies,
)
from backend.ai_control_plane.execution.registry import ExecutionRegistry
from backend.ai_control_plane.learning.learning_pipeline import LearningPipeline
from backend.ai_control_plane.monitoring.telemetry import TelemetryService
from backend.ai_control_plane.policy.policy_engine import PolicyEngine
from backend.ai_control_plane.resources.resource_manager import ResourceManager
from backend.ai_control_plane.result.result_processor import ResultProcessor
from backend.ai_control_plane.tool_registry.service import ToolRegistry
from backend.core.context import RequestContext
from backend.core.errors import AuthorizationError, NotFoundError, ValidationError
from backend.core.ids import new_id
from backend.integrations.temporal.client import WorkflowStartRequest
from backend.security.permissions import Permission
from backend.services.context_service import ContextService

# Simple model price used for cost accounting (USD per 1k tokens). Real pricing
# comes from the model/provider registry later; kept here as a single constant.
_MODEL_USD_PER_1K = 0.01


class AgentExecutionGateway:
    def __init__(
        self,
        *,
        agents: AgentRegistry,
        tools: ToolRegistry,
        executions: ExecutionRegistry,
        context: ContextService,
        firewall: ContextFirewall,
        policy: PolicyEngine,
        approvals: ApprovalEngine,
        cost: CostService,
        resources: ResourceManager,
        telemetry: TelemetryService,
        learning: LearningPipeline,
        result_processor: ResultProcessor,
        temporal: TemporalConnector,
        crewai: CrewAIConnector,
        permissions,
        # optional side-effect sinks for the result processor
        lead_score_sink=None,
        memory_sink=None,
        # optional Phase 3 request builder for entity-grounded context
        request_builder=None,
    ) -> None:
        self._agents = agents
        self._tools = tools
        self._executions = executions
        self._context = context
        self._firewall = firewall
        self._policy = policy
        self._approvals = approvals
        self._cost = cost
        self._resources = resources
        self._telemetry = telemetry
        self._learning = learning
        self._result_processor = result_processor
        self._temporal = temporal
        self._crewai = crewai
        self._permissions = permissions
        self._lead_score_sink = lead_score_sink
        self._memory_sink = memory_sink
        self._request_builder = request_builder

    # --- public API -----------------------------------------------------------

    def start_execution(
        self,
        ctx: RequestContext,
        *,
        agent_name: str,
        inputs: Optional[dict[str, Any]] = None,
        associations: Optional[dict[str, str]] = None,
        requested_model: str = "",
        requested_tool_ids: Optional[list[str]] = None,
        expected_output: Optional[dict[str, Any]] = None,
        action: Optional[str] = None,
    ) -> Execution:
        # 1) Permission gate (authentication already established on ctx).
        self._permissions.require(ctx, Permission.START_EXECUTIONS.value)
        inputs = inputs or {}
        associations = associations or {}

        # 2) Agent validation.
        agent = self._agents.get_by_name(ctx, agent_name)
        if not agent:
            raise NotFoundError(f"agent '{agent_name}' is not registered")
        agent_usable = self._agents.is_usable(agent, ctx.require_workspace())

        # 3) Tool validation.
        requested_tools = [self._tools.get(ctx, tid) for tid in (requested_tool_ids or [])]

        # 4) Budget validation (estimate before running).
        estimated = 0.02 * (1 + len(requested_tools))
        budget_ok = self._cost.has_budget(ctx, estimated)

        # 5) Resource / rate validation.
        rate_ok = self._resources.can_admit(ctx)

        # 6) Model resolution.
        allowed_models = self._config_models(ctx)
        model = requested_model or (allowed_models[0] if allowed_models else "gpt-4.1")

        # 7) Policy evaluation.
        decision = self._policy.evaluate(
            ctx, agent=agent, requested_tools=requested_tools, requested_model=model,
            allowed_models=allowed_models, budget_ok=budget_ok, rate_ok=rate_ok,
            agent_usable=agent_usable,
        )
        if not decision.allowed:
            self._executions._events.publish(  # noqa: SLF001 - deliberate event
                ctx, ControlPlaneEvents.POLICY_VIOLATION,
                {"agent": agent_name, "violations": decision.violations},
            )
            raise AuthorizationError(
                "execution blocked by policy", details={"violations": decision.violations}
            )

        # 8) Create the execution record.
        execution = Execution(
            id=new_id("exec"),
            agent_id=agent.id,
            agent_name=agent.name,
            lead_id=associations.get("lead_id"),
            company_id=associations.get("company_id"),
            campaign_id=associations.get("campaign_id"),
            deal_id=associations.get("deal_id"),
            session_id=ctx.session_id,
            priority=agent.priority,
            inputs=inputs,
            requires_approval=decision.requires_approval or (action in _sensitive()),
        )
        execution = self._executions.create(ctx, execution)

        # 9) Queue + validate.
        self._resources.enqueue(ctx)
        execution = self._executions.transition(ctx, execution, ExecutionStatus.QUEUED)
        execution = self._executions.transition(ctx, execution, ExecutionStatus.VALIDATING)

        # 10) Approval branch — pause here; resume on grant.
        if execution.requires_approval:
            self._approvals.request(
                ctx, execution_id=execution.id, action=action or "agent_execution",
                reason=f"agent {agent.name} requires approval",
            )
            execution = self._executions.transition(ctx, execution, ExecutionStatus.WAITING, reason="awaiting approval")
            return execution

        # 11) Run.
        return self._run(ctx, execution, agent, requested_tools, model, expected_output or {})

    def approve_and_run(self, ctx: RequestContext, execution_id: str) -> Execution:
        """Grant the pending approval for an execution and run it."""
        execution = self._executions.get(ctx, execution_id)
        approval = self._approvals.find_for_execution(ctx, execution_id)
        if not approval:
            raise NotFoundError("no pending approval for this execution")
        self._approvals.grant(ctx, approval.id)
        if execution.status != ExecutionStatus.WAITING:
            raise ValidationError("execution is not awaiting approval")
        agent = self._agents.get(ctx, execution.agent_id or "")
        model = (self._config_models(ctx) or ["gpt-4.1"])[0]
        return self._run(ctx, execution, agent, [], model, {})

    def reject_execution(self, ctx: RequestContext, execution_id: str, *, reason: str = "") -> Execution:
        execution = self._executions.get(ctx, execution_id)
        approval = self._approvals.find_for_execution(ctx, execution_id)
        if approval:
            self._approvals.reject(ctx, approval.id, reason=reason)
        self._resources.dequeue(ctx)
        return self._executions.transition(ctx, execution, ExecutionStatus.CANCELLED, reason=reason or "rejected")

    def cancel_execution(self, ctx: RequestContext, execution_id: str) -> Execution:
        self._permissions.require(ctx, Permission.CANCEL_EXECUTIONS.value)
        execution = self._executions.get(ctx, execution_id)
        if execution.workflow_id:
            try:
                self._temporal.cancel_workflow(execution.workflow_id)
            except KeyError:
                pass
        return self._executions.transition(ctx, execution, ExecutionStatus.CANCELLED, reason="cancelled by user")

    def pause_execution(self, ctx: RequestContext, execution_id: str) -> Execution:
        self._permissions.require(ctx, Permission.CANCEL_EXECUTIONS.value)
        execution = self._executions.get(ctx, execution_id)
        if execution.workflow_id:
            try:
                self._temporal.pause_workflow(execution.workflow_id)
            except KeyError:
                pass
        return self._executions.transition(ctx, execution, ExecutionStatus.PAUSED, reason="paused")

    def retry_execution(self, ctx: RequestContext, execution_id: str) -> Execution:
        self._permissions.require(ctx, Permission.START_EXECUTIONS.value)
        execution = self._executions.get(ctx, execution_id)
        execution.retries += 1
        execution = self._executions.transition(ctx, execution, ExecutionStatus.RETRYING, reason="manual retry")
        agent = self._agents.get(ctx, execution.agent_id or "")
        model = (self._config_models(ctx) or ["gpt-4.1"])[0]
        return self._run(ctx, execution, agent, [], model, {})

    # --- internal run ---------------------------------------------------------

    def _run(self, ctx, execution, agent, requested_tools, model, expected_output) -> Execution:
        self._resources.dequeue(ctx)
        self._resources.acquire(ctx)
        started = time.perf_counter()
        try:
            execution = self._executions.transition(ctx, execution, ExecutionStatus.RUNNING)

            # Context request + firewall.
            # Prefer Phase 3 entity-grounded context when the execution is tied to
            # a business entity; otherwise fall back to the base identity bundle.
            t0 = time.perf_counter()
            raw_context = self._request_context(ctx, execution)
            decision = self._firewall.apply(
                raw_context=raw_context, required_context=agent.required_context, allow_pii=False
            )
            context_ms = int((time.perf_counter() - t0) * 1000)

            # Start the Temporal workflow.
            wf_req = WorkflowStartRequest(
                tenant_id=ctx.require_tenant(), workspace_id=ctx.require_workspace(),
                workflow_type=agent.workflow_name or agent.name, inputs=execution.inputs,
                requested_by=ctx.require_actor().id, request_id=ctx.request_id,
                metadata={"agent": agent.name},
            )
            wf = self._temporal.start_workflow(wf_req)
            execution.workflow_id = wf.workflow_id
            execution.workflow_run_id = wf.run_id
            self._executions._events.publish(  # noqa: SLF001
                ctx, ControlPlaneEvents.WORKFLOW_STARTED, {"workflow_id": wf.workflow_id, "execution_id": execution.id}
            )

            # Build the package and hand it to CrewAI.
            package = self._build_package(ctx, execution, agent, requested_tools, model, decision.allowed_context, expected_output)
            crew_t0 = time.perf_counter()
            result = self._crewai.run(package)
            agent_ms = int((time.perf_counter() - crew_t0) * 1000)

            self._temporal.complete_workflow(wf.workflow_id, failed=not result.ok)
            self._executions._events.publish(  # noqa: SLF001
                ctx, ControlPlaneEvents.WORKFLOW_COMPLETED, {"workflow_id": wf.workflow_id, "execution_id": execution.id}
            )

            # Validate the result before it can touch CRM/memory.
            processed = self._result_processor.process(
                ctx, execution=execution, result=result, expected_output=expected_output,
                lead_score_sink=self._lead_score_sink, memory_sink=self._memory_sink,
            )

            # Record measurements on the execution.
            execution.result = processed.output
            execution.quality = processed.quality
            execution.token_usage = TokenUsage(
                prompt_tokens=result.tokens.get("prompt_tokens", 0),
                completion_tokens=result.tokens.get("completion_tokens", 0),
                total_tokens=result.tokens.get("total_tokens", 0),
                api_calls=result.tokens.get("api_calls", 0),
            )
            execution.cost = CostBreakdown(
                model_usd=round(execution.token_usage.total_tokens / 1000 * _MODEL_USD_PER_1K, 6),
                tool_usd=round(sum(t.unit_cost_usd for t in requested_tools), 6),
            )
            execution.telemetry = Telemetry(
                context_ms=context_ms, agent_ms=agent_ms,
                workflow_ms=agent_ms, tool_ms=result.metrics.get("tool_ms", 0),
                total_ms=int((time.perf_counter() - started) * 1000),
            )

            final_status = ExecutionStatus.FAILED if not result.ok else ExecutionStatus.COMPLETED
            if not result.ok:
                execution.error = result.error
            execution = self._executions.transition(ctx, execution, final_status)

            # Platform accounting + learning signals.
            self._cost.track(ctx, agent_name=agent.name, cost=execution.cost)
            self._telemetry.record(ctx, telemetry=execution.telemetry, success=result.ok, retries=execution.retries)
            self._learning.store(
                ctx, execution_id=execution.id, agent_name=agent.name, agent_version=agent.version,
                prompt_version=agent.metadata.get("prompt_version", "1") if isinstance(getattr(agent, "metadata", None), dict) else "1",
                context_keys=sorted(decision.allowed_context.keys()), output=processed.output,
            )
            return self._executions.save(ctx, execution)
        finally:
            self._resources.release(ctx)

    def _request_context(self, ctx, execution) -> dict[str, Any]:
        """Assemble the raw context for an execution before it hits the firewall.

        With a Phase 3 request builder and an entity association, this is rich,
        entity-grounded context (subject + graph + timeline + memories +
        knowledge). Without either, it degrades to the base identity bundle.
        """
        association = (
            ("lead", execution.lead_id) if execution.lead_id
            else ("company", execution.company_id) if execution.company_id
            else ("deal", execution.deal_id) if execution.deal_id
            else ("campaign", execution.campaign_id) if execution.campaign_id
            else (None, None)
        )
        entity_type, entity_id = association
        if self._request_builder is not None and entity_type and entity_id:
            grounding = self._request_builder.build_grounding(
                ctx, entity_type=entity_type, entity_id=entity_id
            )
            grounding["inputs"] = execution.inputs
            return grounding

        bundle = self._context.build_bundle(ctx)
        return {
            "config": bundle.config,
            "enabled_features": bundle.enabled_features,
            "permissions": bundle.permissions,
            "account": bundle.account or {},
            "inputs": execution.inputs,
        }

    def _build_package(self, ctx, execution, agent, requested_tools, model, context, expected_output) -> AIExecutionPackage:
        return AIExecutionPackage(
            metadata=ExecutionMetadata(
                execution_id=execution.id, tenant_id=ctx.require_tenant(),
                workspace_id=ctx.require_workspace(), agent_id=agent.id, agent_name=agent.name,
                workflow_name=agent.workflow_name or agent.name, requested_by=ctx.require_actor().id,
                request_id=ctx.request_id, priority=agent.priority,
            ),
            context=context,
            permissions=sorted(ctx.permissions),
            available_tools=[{"id": t.id, "name": t.name, "provider": t.provider} for t in requested_tools],
            memory_references=[f"mem:{ctx.workspace_id}"] if agent.memory_access != "none" else [],
            knowledge_references=[],
            limits={"timeout_seconds": agent.limits.timeout_seconds, "max_retries": agent.limits.max_retries},
            policies=ExecutionPolicies(allowed_models=[model], max_retries=agent.limits.max_retries, timeout_seconds=agent.limits.timeout_seconds),
            budget=Budget(max_cost_usd=1.0, max_tokens=100_000, remaining_daily_usd=self._cost.remaining_daily(ctx)),
            expected_output=expected_output,
            workflow_metadata={"workflow_name": agent.workflow_name},
            inputs=execution.inputs,
        )

    def _config_models(self, ctx: RequestContext) -> list[str]:
        model = self._context._config.get(ctx, "ai.model", "gpt-4.1")  # noqa: SLF001
        return [model] if model else []


def _sensitive() -> set[str]:
    from backend.ai_control_plane.approval.approval_engine import SENSITIVE_ACTIONS
    return SENSITIVE_ACTIONS
