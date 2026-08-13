"""The AmbrSDK aggregate and its builder.

`AmbrSDK` composes all namespaces. It is constructed once per process in
`bootstrap.py` and injected wherever the kernel is needed. Nothing in AMBR should
`import` a service directly for use — go through the SDK so the wiring stays in
one place and services remain swappable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    # Imported for typing only — a runtime import would be circular, since
    # bootstrap.py imports this module to build the SDK.
    from backend.bootstrap import ServiceRegistry

from backend.sdk.context_engine_sdk import ContextEngineSDK, build_context_engine_sdk
from backend.sdk.control_plane_sdk import ControlPlaneSDK, build_control_plane_sdk
from backend.sdk.domain_sdk import DomainSDK
from backend.sdk.execution_os_sdk import ExecutionOSSDK, build_execution_os_sdk
from backend.sdk.intelligence_sdk import IntelligenceSDK, build_intelligence_sdk
from backend.sdk.platform_sdk import PlatformSDK, build_platform_sdk
from backend.sdk.namespaces import (
    AuditNamespace,
    AuthNamespace,
    ConfigNamespace,
    ContextNamespace,
    EventsNamespace,
    ExecutionNamespace,
    FeaturesNamespace,
    IdentityNamespace,
    MemoryNamespace,
    NotificationsNamespace,
    PermissionsNamespace,
    SessionsNamespace,
    StorageNamespace,
)


@dataclass
class AmbrSDK:
    auth: AuthNamespace
    permissions: PermissionsNamespace
    config: ConfigNamespace
    events: EventsNamespace
    audit: AuditNamespace
    context: ContextNamespace
    memory: MemoryNamespace
    notifications: NotificationsNamespace
    execution: ExecutionNamespace
    identity: IdentityNamespace
    sessions: SessionsNamespace
    features: FeaturesNamespace
    storage: StorageNamespace
    # Phase 2 business data & domain operating system. Optional so the kernel can
    # still be built without the domain layer (e.g. focused Phase 1 tests).
    domains: Optional[DomainSDK] = None
    # Phase 3 context & memory engine.
    context_engine: Optional[ContextEngineSDK] = None
    # Phase 4 AI Control Plane. `ai` is the full grouping; the fields below alias
    # its most-used namespaces at the top level so callers can write
    # `sdk.execution_plane.start(...)`, `sdk.agents.list(...)`, etc.
    ai: Optional[ControlPlaneSDK] = None
    agents: object = None
    tools: object = None
    workflow: object = None
    cost: object = None
    health: object = None
    policy: object = None
    learning: object = None
    execution_plane: object = None  # control-plane executions (sdk.execution is Phase 1)
    # Phase 5 Execution OS. `exec_os` is the full grouping; the fields below alias
    # its most-used namespaces at the top level.
    exec_os: Optional[ExecutionOSSDK] = None
    automation: object = None
    scheduler: object = None
    approvals: object = None
    human_tasks: object = None
    # Phase 6 Sales Intelligence. `intel` is the full grouping; the fields below
    # alias its most-used namespaces at the top level.
    intel: Optional[IntelligenceSDK] = None
    intelligence: object = None
    signals: object = None
    relationships: object = None
    buying_committee: object = None
    predictions: object = None
    recommendations: object = None
    profiles: object = None
    company: object = None
    market: object = None
    research: object = None
    # Phase 8 Enterprise Platform. `platform` is the full grouping; `search` and
    # `billing` are aliased at the top level.
    platform: Optional[PlatformSDK] = None
    search: object = None
    billing: object = None


def build_sdk(
    services: "ServiceRegistry",
    domains: Optional[DomainSDK] = None,
    control_plane=None,
    context_engine=None,
    execution_os=None,
    sales_intelligence=None,
    platform=None,
) -> AmbrSDK:
    """Assemble the SDK from a populated ServiceRegistry (see bootstrap)."""
    ai = build_control_plane_sdk(control_plane) if control_plane is not None else None
    ce = build_context_engine_sdk(context_engine) if context_engine is not None else None
    xos = build_execution_os_sdk(execution_os) if execution_os is not None else None
    intel = build_intelligence_sdk(sales_intelligence) if sales_intelligence is not None else None
    plat = build_platform_sdk(platform) if platform is not None else None
    return AmbrSDK(
        auth=AuthNamespace(services.auth),
        permissions=PermissionsNamespace(services.permissions),
        config=ConfigNamespace(services.config),
        events=EventsNamespace(services.events),
        audit=AuditNamespace(services.audit),
        context=ContextNamespace(services.context),
        memory=MemoryNamespace(services.memory),
        notifications=NotificationsNamespace(services.notifications),
        execution=ExecutionNamespace(services.execution),
        identity=IdentityNamespace(services.identity),
        sessions=SessionsNamespace(services.sessions),
        features=FeaturesNamespace(services.features),
        storage=StorageNamespace(services.object_storage_adapter),
        domains=domains,
        context_engine=ce,
        ai=ai,
        agents=ai.agents if ai else None,
        tools=ai.tools if ai else None,
        workflow=ai.workflow if ai else None,
        cost=ai.cost if ai else None,
        health=ai.health if ai else None,
        policy=ai.policy if ai else None,
        learning=ai.learning if ai else None,
        execution_plane=ai.executions if ai else None,
        exec_os=xos,
        automation=xos.automation if xos else None,
        scheduler=xos.scheduler if xos else None,
        approvals=xos.approvals if xos else None,
        human_tasks=xos.human_tasks if xos else None,
        intel=intel,
        intelligence=intel.intelligence if intel else None,
        signals=intel.signals if intel else None,
        relationships=intel.relationships if intel else None,
        buying_committee=intel.buying_committee if intel else None,
        predictions=intel.predictions if intel else None,
        recommendations=intel.recommendations if intel else None,
        profiles=intel.profiles if intel else None,
        company=intel.company if intel else None,
        market=intel.market if intel else None,
        research=intel.research if intel else None,
        platform=plat,
        search=plat.search if plat else None,
        billing=plat.billing if plat else None,
    )
