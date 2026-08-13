"""Temporal client — starts and tracks external workflow executions.

Temporal is the durable execution engine that orchestrates long-running,
multi-step business processes (e.g. a multi-touch campaign, an agent pipeline).
AMBR starts workflows and tracks handles; it does not host workflow logic itself.

Workflow ids are namespaced by tenant + workspace so a workflow can always be
traced back to its owning scope and so task queues can be partitioned per tenant.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from backend.core.ids import new_id


@dataclass
class WorkflowStartRequest:
    tenant_id: str
    workspace_id: str
    workflow_type: str
    inputs: dict[str, Any]
    requested_by: str
    request_id: str
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def workflow_id(self) -> str:
        # Deterministic, scope-prefixed workflow id.
        return f"{self.tenant_id}:{self.workspace_id}:{self.workflow_type}:{new_id('wf')}"


@dataclass
class WorkflowHandle:
    workflow_id: str
    run_id: str
    status: str  # "started" | "rejected"


class TemporalClientProtocol(Protocol):
    def start_workflow(self, request: WorkflowStartRequest) -> WorkflowHandle: ...


class NullTemporalClient:
    """No-network reference client for the foundation phase."""

    def start_workflow(self, request: WorkflowStartRequest) -> WorkflowHandle:
        if not request.tenant_id or not request.workspace_id:
            return WorkflowHandle(workflow_id="", run_id="", status="rejected")
        return WorkflowHandle(
            workflow_id=request.workflow_id, run_id=new_id("run"), status="started"
        )


class TemporalClient:
    """Real Temporal SDK client (prepared, not implemented)."""

    def __init__(self, host: str) -> None:
        self.host = host

    def start_workflow(self, request: WorkflowStartRequest) -> WorkflowHandle:  # pragma: no cover
        raise NotImplementedError(
            "TemporalClient is prepared but not implemented in the foundation phase"
        )
