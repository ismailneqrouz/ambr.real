"""Execution OS event catalog (Part 23).

Namespaced `execution.*`, `automation.*`, `approval.*`, `notification.*`,
`queue.*`, `resource.*`. Published through the Phase 1 bus (durable, tenant
scoped) and forwarded to the realtime WebSocket hub so the frontend updates
instantly (Part 19).
"""

from __future__ import annotations


class ExecutionOSEvents:
    # Execution lifecycle (Part 19, 23)
    EXECUTION_CREATED = "execution.created"
    EXECUTION_QUEUED = "execution.queued"
    EXECUTION_STARTED = "execution.started"
    EXECUTION_PROGRESS = "execution.progress"
    EXECUTION_PAUSED = "execution.paused"
    EXECUTION_RESUMED = "execution.resumed"
    EXECUTION_WAITING_APPROVAL = "execution.waiting_approval"
    EXECUTION_BLOCKED = "execution.blocked"
    EXECUTION_COMPLETED = "execution.completed"
    EXECUTION_FAILED = "execution.failed"
    EXECUTION_CANCELLED = "execution.cancelled"
    EXECUTION_RETRYING = "execution.retrying"
    EXECUTION_RECOVERED = "execution.recovered"
    EXECUTION_ARCHIVED = "execution.archived"

    # Automation (Part 23)
    AUTOMATION_TRIGGERED = "automation.triggered"
    AUTOMATION_COMPLETED = "automation.completed"

    # Approvals (Part 23)
    APPROVAL_REQUESTED = "approval.requested"
    APPROVAL_STEP_COMPLETED = "approval.step_completed"
    APPROVAL_COMPLETED = "approval.completed"
    APPROVAL_REJECTED = "approval.rejected"
    APPROVAL_ESCALATED = "approval.escalated"

    # Human tasks
    HUMAN_TASK_CREATED = "human_task.created"
    HUMAN_TASK_COMPLETED = "human_task.completed"

    # Notifications (Part 23)
    NOTIFICATION_SENT = "notification.sent"

    # Platform signals (Part 23)
    QUEUE_OVERFLOW = "queue.overflow"
    RESOURCE_WARNING = "resource.warning"
