"""AIControlPlane aggregate + builder.

Composes every control-plane service into one object, wired once in the
composition root. The builder takes the shared Phase 1/2 services it depends on
(permissions, events, audit, config, context) plus optional side-effect sinks so
the ResultProcessor can push validated outputs into the CRM/memory without the
control plane importing those domains directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from backend.ai_control_plane.agent_registry.repository import InMemoryAgentRepository
from backend.ai_control_plane.agent_registry.service import AgentRegistry
from backend.ai_control_plane.approval.approval_engine import ApprovalEngine
from backend.ai_control_plane.connectors.crewai_connector import CrewAIConnector
from backend.ai_control_plane.connectors.temporal_connector import TemporalConnector
from backend.ai_control_plane.context_firewall.firewall import ContextFirewall
from backend.ai_control_plane.cost.cost_service import CostService
from backend.ai_control_plane.execution.registry import ExecutionRegistry
from backend.ai_control_plane.execution.repository import InMemoryExecutionRepository
from backend.ai_control_plane.gateway.execution_gateway import AgentExecutionGateway
from backend.ai_control_plane.learning.learning_pipeline import LearningPipeline
from backend.ai_control_plane.monitoring.health_monitor import HealthMonitor
from backend.ai_control_plane.monitoring.telemetry import TelemetryService
from backend.ai_control_plane.policy.policy_engine import PolicyEngine
from backend.ai_control_plane.realtime.hub import RealtimeHub
from backend.ai_control_plane.resources.resource_manager import ResourceManager
from backend.ai_control_plane.result.result_processor import ResultProcessor
from backend.ai_control_plane.tool_registry.repository import InMemoryToolRepository
from backend.ai_control_plane.tool_registry.service import ToolRegistry
from backend.repositories.base import InMemoryStore
from backend.services.audit_service import AuditService
from backend.services.configuration_service import ConfigurationService
from backend.services.context_service import ContextService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService


@dataclass
class AIControlPlane:
    agents: AgentRegistry
    tools: ToolRegistry
    executions: ExecutionRegistry
    firewall: ContextFirewall
    policy: PolicyEngine
    approvals: ApprovalEngine
    cost: CostService
    resources: ResourceManager
    health: HealthMonitor
    telemetry: TelemetryService
    learning: LearningPipeline
    result_processor: ResultProcessor
    temporal: TemporalConnector
    crewai: CrewAIConnector
    realtime: RealtimeHub
    gateway: AgentExecutionGateway


def build_control_plane(
    *,
    store: InMemoryStore,
    permissions: PermissionService,
    events: EventService,
    audit: AuditService,
    config: ConfigurationService,
    context: ContextService,
    timeline: TimelineService,
    lead_score_sink: Optional[Callable] = None,
    memory_sink: Optional[Callable] = None,
    request_builder=None,
) -> AIControlPlane:
    # Registries.
    agents = AgentRegistry(
        repository=InMemoryAgentRepository(store), permissions=permissions, events=events, audit=audit
    )
    tools = ToolRegistry(
        repository=InMemoryToolRepository(store), permissions=permissions, events=events, audit=audit
    )
    executions = ExecutionRegistry(
        repository=InMemoryExecutionRepository(store), permissions=permissions, events=events, audit=audit
    )

    # Boundary + policy.
    firewall = ContextFirewall()
    policy = PolicyEngine()
    approvals = ApprovalEngine(permissions=permissions, events=events, audit=audit)

    # Platform services.
    cost = CostService(config=config, permissions=permissions, events=events)
    resources = ResourceManager(config=config)
    health = HealthMonitor(permissions=permissions, events=events)
    telemetry = TelemetryService()
    learning = LearningPipeline(events=events)
    result_processor = ResultProcessor(timeline=timeline)

    # Connectors + realtime.
    temporal = TemporalConnector()
    crewai = CrewAIConnector()
    realtime = RealtimeHub()

    gateway = AgentExecutionGateway(
        agents=agents, tools=tools, executions=executions, context=context, firewall=firewall,
        policy=policy, approvals=approvals, cost=cost, resources=resources, telemetry=telemetry,
        learning=learning, result_processor=result_processor, temporal=temporal, crewai=crewai,
        permissions=permissions, lead_score_sink=lead_score_sink, memory_sink=memory_sink,
        request_builder=request_builder,
    )

    return AIControlPlane(
        agents=agents, tools=tools, executions=executions, firewall=firewall, policy=policy,
        approvals=approvals, cost=cost, resources=resources, health=health, telemetry=telemetry,
        learning=learning, result_processor=result_processor, temporal=temporal, crewai=crewai,
        realtime=realtime, gateway=gateway,
    )
