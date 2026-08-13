"""ExecutionOS aggregate + builder.

Composes every Execution OS subsystem and wires the cross-cutting handlers and
trigger resolver. Built once in the composition root, after the domain layer and
the AI control plane (whose services the handlers dispatch to).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from backend.core.context import RequestContext
from backend.execution_os.automation.automation_engine import AutomationEngine
from backend.execution_os.automation.registry import (
    AutomationRegistry,
    InMemoryAutomationRepository,
)
from backend.execution_os.automation.rule_engine import RuleEngine
from backend.execution_os.automation.trigger_engine import TriggerEngine
from backend.execution_os.approvals.approval_center import ApprovalCenter
from backend.execution_os.dependencies.dependency_engine import DependencyEngine
from backend.execution_os.history.history import ExecutionHistory
from backend.execution_os.history.snapshots import SnapshotStore
from backend.execution_os.human_tasks.human_tasks import HumanTaskService
from backend.execution_os.manager.execution_manager import ExecutionManager
from backend.execution_os.manager.handlers import HandlerRegistry, register_default_handlers
from backend.execution_os.metrics.execution_metrics import ExecutionMetrics
from backend.execution_os.notifications.notification_center import NotificationCenter
from backend.execution_os.priority.priority_engine import PriorityEngine
from backend.execution_os.queue.queue_service import QueueService
from backend.execution_os.repository import InMemoryExecutionOSRepository
from backend.execution_os.retry.retry_manager import RetryManager
from backend.execution_os.scheduler.resource_scheduler import ResourceScheduler
from backend.execution_os.scheduler.scheduler import Scheduler
from backend.execution_os.search.execution_search import ExecutionSearch
from backend.repositories.base import InMemoryStore
from backend.services.audit_service import AuditService
from backend.services.configuration_service import ConfigurationService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService

# Map an entity type to the DomainSDK service attribute (for trigger facts).
_ENTITY_SERVICE_ATTR = {
    "lead": "leads", "company": "companies", "contact": "contacts", "deal": "deals",
    "client": "clients", "campaign": "campaigns", "meeting": "meetings", "task": "tasks",
}


@dataclass
class ExecutionOS:
    manager: ExecutionManager
    handlers: HandlerRegistry
    queue: QueueService
    priority: PriorityEngine
    dependencies: DependencyEngine
    resources: ResourceScheduler
    retry: RetryManager
    approvals: ApprovalCenter
    human_tasks: HumanTaskService
    notifications: NotificationCenter
    history: ExecutionHistory
    snapshots: SnapshotStore
    scheduler: Scheduler
    search: ExecutionSearch
    metrics: ExecutionMetrics
    automations: AutomationRegistry
    automation_engine: AutomationEngine
    trigger_engine: TriggerEngine
    rules: RuleEngine


def build_execution_os(
    *,
    store: InMemoryStore,
    permissions: PermissionService,
    events: EventService,
    audit: AuditService,
    config: ConfigurationService,
    ai=None,        # ControlPlaneSDK (Phase 4)
    domains=None,   # DomainSDK (Phase 2)
) -> ExecutionOS:
    repo = InMemoryExecutionOSRepository(store)

    notifications = NotificationCenter(permissions=permissions, events=events)
    queue = QueueService(repository=repo)
    priority = PriorityEngine()
    dependencies = DependencyEngine(repository=repo)
    resources = ResourceScheduler(config=config, events=events)
    retry = RetryManager()
    approvals = ApprovalCenter(permissions=permissions, events=events, audit=audit)
    human_tasks = HumanTaskService(permissions=permissions, events=events)
    history = ExecutionHistory()
    snapshots = SnapshotStore()

    handlers = HandlerRegistry()
    register_default_handlers(handlers, ai=ai, domains=domains, notifications=notifications)

    manager = ExecutionManager(
        repository=repo, handlers=handlers, queue=queue, priority=priority,
        dependencies=dependencies, resources=resources, retry=retry, approvals=approvals,
        history=history, snapshots=snapshots, notifications=notifications,
        permissions=permissions, events=events, audit=audit,
    )
    manager.bind_events()

    rules = RuleEngine()
    automations = AutomationRegistry(
        repository=InMemoryAutomationRepository(store), permissions=permissions, events=events
    )
    automation_engine = AutomationEngine(
        manager=manager, registry=automations, rules=rules, permissions=permissions, events=events
    )

    def _entity_resolver(ctx: RequestContext, entity_type: str, entity_id: str) -> Optional[dict[str, Any]]:
        if domains is None:
            return None
        attr = _ENTITY_SERVICE_ATTR.get(entity_type)
        service = getattr(domains, attr, None) if attr else None
        if service is None:
            return None
        try:
            entity = service.find(ctx, entity_id)
        except Exception:  # noqa: BLE001
            return None
        if not entity:
            return None
        keep = ["status", "stage", "priority", "lead_score", "intent_score", "fit_score", "value"]
        return {k: getattr(entity, k) for k in keep if hasattr(entity, k)}

    trigger_engine = TriggerEngine(
        registry=automations, engine=automation_engine, entity_resolver=_entity_resolver
    )

    scheduler = Scheduler()
    search = ExecutionSearch(repository=repo, permissions=permissions)
    metrics = ExecutionMetrics(repository=repo, permissions=permissions)

    return ExecutionOS(
        manager=manager, handlers=handlers, queue=queue, priority=priority,
        dependencies=dependencies, resources=resources, retry=retry, approvals=approvals,
        human_tasks=human_tasks, notifications=notifications, history=history, snapshots=snapshots,
        scheduler=scheduler, search=search, metrics=metrics, automations=automations,
        automation_engine=automation_engine, trigger_engine=trigger_engine, rules=rules,
    )
