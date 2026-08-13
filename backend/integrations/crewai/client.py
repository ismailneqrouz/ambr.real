"""CrewAI client — dispatches agent executions to the external CrewAI service.

AMBR does not run agents; it hands a fully-formed, tenant-scoped dispatch request
to CrewAI and receives an execution handle. The `NullCrewAIClient` is the
foundation-phase implementation: it validates and echoes a handle without any
network call, so the control-plane wiring can be exercised end-to-end before the
real service exists. The real `CrewAIClient` (HTTP) is stubbed.

Crucially, every dispatch carries tenant_id + workspace_id so the external system
can maintain its own isolation and so results can be routed back to the correct
scope.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional, Protocol

from backend.core.ids import new_id


@dataclass
class AgentDispatchRequest:
    tenant_id: str
    workspace_id: str
    agent_type: str            # which external CrewAI crew/agent to run
    inputs: dict[str, Any]     # task inputs (leads, prompts, parameters)
    requested_by: str          # actor id
    request_id: str
    # AMBR never sends secrets in inputs; integration credentials are resolved
    # by the external side from the tenant binding, not passed here.
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentDispatchResult:
    execution_id: str
    status: str  # "accepted" | "rejected"
    detail: Optional[str] = None


class CrewAIClientProtocol(Protocol):
    def dispatch(self, request: AgentDispatchRequest) -> AgentDispatchResult: ...


class NullCrewAIClient:
    """No-network reference client used in the foundation phase.

    Accepts a well-formed request and returns a synthetic execution handle. This
    lets the ExecutionService, permission gating, event emission, and audit trail
    all run without the external service being present.
    """

    def dispatch(self, request: AgentDispatchRequest) -> AgentDispatchResult:
        if not request.tenant_id or not request.workspace_id:
            return AgentDispatchResult(
                execution_id="", status="rejected", detail="missing tenant/workspace scope"
            )
        return AgentDispatchResult(execution_id=new_id("agentexec"), status="accepted")


class CrewAIClient:
    """HTTP client to the external CrewAI gateway (prepared, not implemented)."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url

    def dispatch(self, request: AgentDispatchRequest) -> AgentDispatchResult:  # pragma: no cover
        raise NotImplementedError(
            "CrewAIClient HTTP transport is prepared but not implemented in the foundation phase"
        )
