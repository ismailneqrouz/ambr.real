"""AI Control Plane event catalog (Part 22).

Every meaningful control-plane action becomes an event, published through the
Phase 1 event bus (so it is durable, tenant-scoped, and fanned out to workers /
Kafka just like every other AMBR event).
"""

from __future__ import annotations


class ControlPlaneEvents:
    # Registration
    AGENT_REGISTERED = "ai.agent.registered"
    AGENT_UPDATED = "ai.agent.updated"
    TOOL_REGISTERED = "ai.tool.registered"
    TOOL_UPDATED = "ai.tool.updated"

    # Execution lifecycle
    EXECUTION_CREATED = "ai.execution.created"
    EXECUTION_QUEUED = "ai.execution.queued"
    EXECUTION_STARTED = "ai.execution.started"
    EXECUTION_PROGRESS = "ai.execution.progress"
    EXECUTION_COMPLETED = "ai.execution.completed"
    EXECUTION_FAILED = "ai.execution.failed"
    EXECUTION_CANCELLED = "ai.execution.cancelled"
    EXECUTION_PAUSED = "ai.execution.paused"
    EXECUTION_RESUMED = "ai.execution.resumed"
    EXECUTION_TIMEOUT = "ai.execution.timeout"

    # Workflow (Temporal)
    WORKFLOW_STARTED = "ai.workflow.started"
    WORKFLOW_COMPLETED = "ai.workflow.completed"
    WORKFLOW_SIGNALLED = "ai.workflow.signalled"

    # Approvals
    APPROVAL_REQUESTED = "ai.approval.requested"
    APPROVAL_GRANTED = "ai.approval.granted"
    APPROVAL_REJECTED = "ai.approval.rejected"

    # Platform signals
    COST_UPDATED = "ai.cost.updated"
    HEALTH_CHANGED = "ai.health.changed"
    POLICY_VIOLATION = "ai.policy.violation"
    LEARNING_SIGNAL = "ai.learning.signal"
