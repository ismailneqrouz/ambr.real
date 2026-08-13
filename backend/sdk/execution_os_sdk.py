"""Execution OS SDK (Part 21).

Extends AMBR's internal language with the Business Execution OS, grouped under
`sdk.exec_os`, with the most-used namespaces aliased at the SDK top level
(`sdk.automation`, `sdk.scheduler`, `sdk.approvals`, `sdk.human_tasks`). Every
method takes an explicit RequestContext.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from backend.core.context import RequestContext
from backend.execution_os.execution_os import ExecutionOS


class ExecutionsNamespace:
    def __init__(self, os: ExecutionOS) -> None:
        self._os = os

    def create(self, ctx: RequestContext, *, execution_type: str, **kwargs: Any):
        return self._os.manager.create(ctx, execution_type=execution_type, **kwargs)

    def get(self, ctx: RequestContext, execution_id: str):
        return self._os.manager.get(ctx, execution_id)

    def list(self, ctx: RequestContext, **kwargs: Any):
        return self._os.manager.list(ctx, **kwargs)

    def list_active(self, ctx: RequestContext):
        return self._os.manager.list_active(ctx)

    def pause(self, ctx: RequestContext, execution_id: str):
        return self._os.manager.pause(ctx, execution_id)

    def resume(self, ctx: RequestContext, execution_id: str):
        return self._os.manager.resume(ctx, execution_id)

    def cancel(self, ctx: RequestContext, execution_id: str):
        return self._os.manager.cancel(ctx, execution_id)

    def retry(self, ctx: RequestContext, execution_id: str):
        return self._os.manager.retry(ctx, execution_id)

    def archive(self, ctx: RequestContext, execution_id: str):
        return self._os.manager.archive(ctx, execution_id)

    def recover(self, ctx: RequestContext):
        return self._os.manager.recover_workspace(ctx)

    def history(self, ctx: RequestContext, execution_id: str):
        return self._os.history.for_execution(ctx, execution_id)

    def snapshots(self, ctx: RequestContext, execution_id: str):
        return self._os.snapshots.for_execution(ctx, execution_id)

    def search(self, ctx: RequestContext, **filters: Any):
        return self._os.search.search(ctx, **filters)


class AutomationNamespace:
    def __init__(self, os: ExecutionOS) -> None:
        self._os = os

    def create(self, ctx: RequestContext, **kwargs: Any):
        return self._os.automations.create(ctx, **kwargs)

    def from_template(self, ctx: RequestContext, template_key: str):
        return self._os.automations.create_from_template(ctx, template_key)

    def list(self, ctx: RequestContext):
        return self._os.automations.list(ctx)

    def get(self, ctx: RequestContext, automation_id: str):
        return self._os.automations.get(ctx, automation_id)

    def set_enabled(self, ctx: RequestContext, automation_id: str, enabled: bool):
        return self._os.automations.set_enabled(ctx, automation_id, enabled)

    def run(self, ctx: RequestContext, automation_id: str, *, facts: Optional[dict] = None):
        return self._os.automation_engine.run_manual(ctx, automation_id, facts=facts)

    def validate(self, rule: Optional[dict], facts: dict) -> bool:
        return self._os.rules.evaluate(rule, facts)


class ApprovalsNamespace:
    def __init__(self, os: ExecutionOS) -> None:
        self._os = os

    def request(self, ctx: RequestContext, **kwargs: Any):
        return self._os.approvals.request(ctx, **kwargs)

    def pending(self, ctx: RequestContext):
        return self._os.approvals.list_pending(ctx)

    def approve(self, ctx: RequestContext, approval_id: str, *, comment: str = ""):
        return self._os.approvals.approve(ctx, approval_id, comment=comment)

    def reject(self, ctx: RequestContext, approval_id: str, *, reason: str = ""):
        return self._os.approvals.reject(ctx, approval_id, reason=reason)

    def escalate(self, ctx: RequestContext, approval_id: str):
        return self._os.approvals.escalate(ctx, approval_id)


class HumanTasksNamespace:
    def __init__(self, os: ExecutionOS) -> None:
        self._os = os

    def create(self, ctx: RequestContext, **kwargs: Any):
        return self._os.human_tasks.create(ctx, **kwargs)

    def pending(self, ctx: RequestContext):
        return self._os.human_tasks.list_pending(ctx)

    def complete(self, ctx: RequestContext, task_id: str, *, decision: str, comment: str = ""):
        return self._os.human_tasks.complete(ctx, task_id, decision=decision, comment=comment)


class NotificationsCenterNamespace:
    def __init__(self, os: ExecutionOS) -> None:
        self._os = os

    def send(self, ctx: RequestContext, **kwargs: Any):
        return self._os.notifications.send(ctx, **kwargs)

    def list(self, ctx: RequestContext, *, unread_only: bool = False):
        return self._os.notifications.list_for_actor(ctx, unread_only=unread_only)

    def mark_read(self, ctx: RequestContext, notification_id: str):
        self._os.notifications.mark_read(ctx, notification_id)


class SchedulerNamespace:
    def __init__(self, os: ExecutionOS) -> None:
        self._os = os

    def schedule(self, ctx: RequestContext, **kwargs: Any):
        return self._os.scheduler.schedule(ctx, **kwargs)

    def list(self, ctx: RequestContext):
        return self._os.scheduler.list(ctx)

    def cancel(self, ctx: RequestContext, job_id: str):
        self._os.scheduler.cancel(ctx, job_id)


class ExecResourcesNamespace:
    def __init__(self, os: ExecutionOS) -> None:
        self._os = os

    def snapshot(self, ctx: RequestContext):
        return self._os.resources.snapshot(ctx)

    # Alias matching the spec's sdk.resources.allocate() intent.
    def allocate(self, ctx: RequestContext, queue: str = "default"):
        self._os.resources.acquire(ctx, queue)


class QueuesNamespace:
    def __init__(self, os: ExecutionOS) -> None:
        self._os = os

    def snapshots(self, ctx: RequestContext):
        return self._os.queue.all_snapshots(ctx)

    def snapshot(self, ctx: RequestContext, queue: str):
        return self._os.queue.snapshot(ctx, queue)


class MetricsNamespace:
    def __init__(self, os: ExecutionOS) -> None:
        self._os = os

    def overview(self, ctx: RequestContext):
        return self._os.metrics.overview(ctx)


@dataclass
class ExecutionOSSDK:
    executions: ExecutionsNamespace
    automation: AutomationNamespace
    approvals: ApprovalsNamespace
    human_tasks: HumanTasksNamespace
    notifications: NotificationsCenterNamespace
    scheduler: SchedulerNamespace
    resources: ExecResourcesNamespace
    queues: QueuesNamespace
    metrics: MetricsNamespace


def build_execution_os_sdk(os: ExecutionOS) -> ExecutionOSSDK:
    return ExecutionOSSDK(
        executions=ExecutionsNamespace(os),
        automation=AutomationNamespace(os),
        approvals=ApprovalsNamespace(os),
        human_tasks=HumanTasksNamespace(os),
        notifications=NotificationsCenterNamespace(os),
        scheduler=SchedulerNamespace(os),
        resources=ExecResourcesNamespace(os),
        queues=QueuesNamespace(os),
        metrics=MetricsNamespace(os),
    )
