"""AMBR AI Control Plane (Phase 4).

AMBR is to AI execution what Kubernetes is to containers: it does not perform the
work, it *manages* the work. Reasoning lives in CrewAI; durable orchestration
lives in Temporal. This module is the operating system that controls both.

Nothing here contains business reasoning. The control plane manages: context,
permissions, execution, orchestration, tracking, monitoring, learning, storage,
and analytics — and it is the single entry point through which every AI execution
must pass. Nothing bypasses it.

Composition:

    AIControlPlane (control_plane.py)
      ├─ AgentRegistry            agents are metadata, never implementation
      ├─ ToolRegistry             tools are metadata, never implementation
      ├─ ExecutionRegistry        the searchable record of every execution
      ├─ ContextFirewall          narrows/sanitizes context before it leaves AMBR
      ├─ PolicyEngine             every execution must satisfy policy
      ├─ ApprovalEngine           some executions require human approval
      ├─ CostService              track spend across every dimension
      ├─ ResourceManager          throttle by capacity / limits
      ├─ HealthMonitor            liveness of every external dependency
      ├─ TelemetryService         timing + success/failure signals
      ├─ LearningPipeline         collect learning signals (never train models)
      ├─ ResultProcessor          validate outputs before they touch CRM/memory
      ├─ TemporalConnector        start/signal/query external workflows
      ├─ CrewAIConnector          hand CrewAI one AIExecutionPackage
      ├─ RealtimeHub              push execution updates to the frontend
      └─ AgentExecutionGateway    the single pipeline that ties it all together
"""

from backend.ai_control_plane.control_plane import AIControlPlane, build_control_plane

__all__ = ["AIControlPlane", "build_control_plane"]
