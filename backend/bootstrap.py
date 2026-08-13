"""Composition root.

The single place where concrete adapters are chosen and dependencies are wired.
Everything upstream (services, SDK, API) depends on abstractions; this module
resolves them into instances based on `Settings`. Swapping `AMBR_STORAGE_MODE` or
`AMBR_EVENT_BUS_MODE` to `external` changes only the bindings here.

Wiring order respects the dependency graph:
    store -> repositories -> low-level services (event/audit) -> domain services
    -> execution/context/memory -> SDK.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.core.config import Settings, get_settings
from backend.core.errors import ConfigurationError
from backend.core.logging import get_logger
from backend.events.bus import InMemoryEventBus
from backend.integrations.crewai.client import NullCrewAIClient
from backend.integrations.temporal.client import NullTemporalClient
from backend.repositories.base import InMemoryStore
from backend.repositories.memory import (
    InMemoryAuditRepository,
    InMemoryEventRepository,
    InMemoryOrganizationRepository,
    InMemoryRoleRepository,
    InMemorySessionRepository,
    InMemoryTeamRepository,
    InMemoryTenantRepository,
    InMemoryUserRepository,
    InMemoryWorkspaceRepository,
)
from backend.sdk.sdk import AmbrSDK, build_sdk
from backend.sdk.domain_sdk import DomainSDK
from backend.services.audit_service import AuditService
from backend.services.auth_service import AuthService
from backend.services.configuration_service import ConfigurationService
from backend.services.context_service import ContextService
from backend.services.event_service import EventService
from backend.services.execution_service import ExecutionService
from backend.services.feature_flag_service import FeatureFlagService
from backend.services.identity_service import IdentityService
from backend.services.memory_service import MemoryService
from backend.services.notification_service import NotificationService
from backend.services.permission_service import PermissionService
from backend.services.session_service import SessionService

# --- Phase 2: domain layer ---------------------------------------------------
from backend.domain.relationships import RelationshipEngine
from backend.services.timeline_service import InMemoryTimelineRepository, TimelineService
from backend.services.analytics_service.service import AnalyticsService
from backend.services.campaign_service import CampaignService, InMemoryCampaignRepository
from backend.services.client_service import ClientService, InMemoryClientRepository
from backend.services.communication_service import (
    CommunicationService,
    InMemoryCommunicationRepository,
)
from backend.services.company_service import CompanyService, InMemoryCompanyRepository
from backend.services.contact_service import ContactService, InMemoryContactRepository
from backend.services.deal_service import DealService, InMemoryDealRepository
from backend.services.knowledge_service import InMemoryKnowledgeRepository, KnowledgeService
from backend.services.lead_service import InMemoryLeadRepository, LeadService
from backend.services.meeting_service import InMemoryMeetingRepository, MeetingService
from backend.services.task_service import InMemoryTaskRepository, TaskService

# --- Phase 3: context & memory engine ----------------------------------------
from backend.context_engine.engine import ContextEngine, build_context_engine

# --- Phase 4: AI control plane -----------------------------------------------
from backend.ai_control_plane.control_plane import AIControlPlane, build_control_plane
from backend.sdk.control_plane_sdk import build_control_plane_sdk
from backend.security.permissions import Permission

# --- Phase 5: execution operating system -------------------------------------
from backend.execution_os.execution_os import ExecutionOS, build_execution_os

# --- Phase 6: sales intelligence platform ------------------------------------
from backend.sales_intelligence.sales_intelligence import (
    SalesIntelligence,
    build_sales_intelligence,
)
from backend.sdk.execution_os_sdk import build_execution_os_sdk
from backend.sdk.intelligence_sdk import build_intelligence_sdk

# --- Phase 8: enterprise platform --------------------------------------------
from backend.platform.platform import Platform, build_platform

logger = get_logger("ambr.bootstrap")


@dataclass
class ServiceRegistry:
    """Holds every constructed service. Consumed by `build_sdk`."""

    auth: AuthService
    permissions: PermissionService
    config: ConfigurationService
    events: EventService
    audit: AuditService
    context: ContextService
    memory: MemoryService
    notifications: NotificationService
    execution: ExecutionService
    identity: IdentityService
    sessions: SessionService
    features: FeatureFlagService
    object_storage_adapter: object | None = None


@dataclass
class Kernel:
    """The fully-wired backend. Held by the API app and by workers/tests."""

    settings: Settings
    sdk: AmbrSDK
    services: ServiceRegistry
    store: InMemoryStore
    domains: DomainSDK | None = None
    context_engine: ContextEngine | None = None
    control_plane: AIControlPlane | None = None
    execution_os: ExecutionOS | None = None
    sales_intelligence: SalesIntelligence | None = None
    platform: Platform | None = None


def _build_domain_layer(
    *,
    store: InMemoryStore,
    permissions: PermissionService,
    events: EventService,
    audit: AuditService,
) -> DomainSDK:
    """Construct the Phase 2 domain services (Data & Domain Operating System).

    Cross-cutting domain infrastructure (timeline, relationships) is shared by
    every domain service so that timelines and the relationship graph are unified
    across the whole business data layer.
    """
    # Shared domain infrastructure.
    timeline = TimelineService(repository=InMemoryTimelineRepository(), permissions=permissions)
    relationships = RelationshipEngine()

    common = dict(permissions=permissions, events=events, audit=audit, timeline=timeline)

    companies = CompanyService(repository=InMemoryCompanyRepository(store), **common)
    clients = ClientService(repository=InMemoryClientRepository(store), relationships=relationships, **common)
    contacts = ContactService(repository=InMemoryContactRepository(store), relationships=relationships, **common)
    leads = LeadService(repository=InMemoryLeadRepository(store), relationships=relationships, **common)
    deals = DealService(repository=InMemoryDealRepository(store), relationships=relationships, **common)
    campaigns = CampaignService(repository=InMemoryCampaignRepository(store), **common)
    communications = CommunicationService(
        repository=InMemoryCommunicationRepository(store), relationships=relationships, **common
    )
    meetings = MeetingService(repository=InMemoryMeetingRepository(store), relationships=relationships, **common)
    tasks = TaskService(repository=InMemoryTaskRepository(store), relationships=relationships, **common)
    knowledge = KnowledgeService(repository=InMemoryKnowledgeRepository(store), **common)

    analytics = AnalyticsService(
        permissions=permissions,
        leads=leads._repo,          # analytics reads through scoped repositories
        deals=deals._repo,
        campaigns=campaigns._repo,
        communications=communications._repo,
        meetings=meetings._repo,
    )

    return DomainSDK(
        companies=companies,
        clients=clients,
        contacts=contacts,
        leads=leads,
        deals=deals,
        campaigns=campaigns,
        communications=communications,
        meetings=meetings,
        tasks=tasks,
        knowledge=knowledge,
        timeline=timeline,
        relationships=relationships,
        analytics=analytics,
    )


def build_kernel(settings: Settings | None = None) -> Kernel:
    settings = settings or get_settings()

    if settings.storage_mode == "external":
        raise ConfigurationError(
            "external storage adapters are prepared but not implemented in the "
            "foundation phase; set AMBR_STORAGE_MODE=memory"
        )
    if settings.event_bus_mode == "external":
        raise ConfigurationError(
            "external event bus is prepared but not implemented; set AMBR_EVENT_BUS_MODE=memory"
        )

    # --- storage layer --------------------------------------------------------
    store = InMemoryStore()
    tenants = InMemoryTenantRepository(store)
    organizations = InMemoryOrganizationRepository(store)
    workspaces = InMemoryWorkspaceRepository(store)
    users = InMemoryUserRepository(store)
    roles = InMemoryRoleRepository(store)
    teams = InMemoryTeamRepository(store)
    sessions_repo = InMemorySessionRepository(store)
    event_repo = InMemoryEventRepository(store)
    audit_repo = InMemoryAuditRepository(store)

    # --- event bus + low-level services --------------------------------------
    bus = InMemoryEventBus(event_repo)
    events = EventService(bus)
    audit = AuditService(audit_repo)

    # --- domain services ------------------------------------------------------
    permissions = PermissionService(roles)
    identity = IdentityService(
        tenants=tenants,
        organizations=organizations,
        workspaces=workspaces,
        users=users,
        roles=roles,
        teams=teams,
        events=events,
        audit=audit,
    )
    auth = AuthService(identity=identity, permissions=permissions)
    sessions = SessionService(sessions=sessions_repo, events=events)
    config = ConfigurationService(events=events, audit=audit)
    features = FeatureFlagService(events=events, audit=audit)
    notifications = NotificationService()
    context = ContextService(config=config, features=features)
    memory = MemoryService(permissions=permissions, events=events, audit=audit)

    # --- external AI control plane -------------------------------------------
    crewai = NullCrewAIClient()
    temporal = NullTemporalClient()
    execution = ExecutionService(
        crewai=crewai,
        temporal=temporal,
        permissions=permissions,
        features=features,
        config=config,
        events=events,
        audit=audit,
    )

    registry = ServiceRegistry(
        auth=auth,
        permissions=permissions,
        config=config,
        events=events,
        audit=audit,
        context=context,
        memory=memory,
        notifications=notifications,
        execution=execution,
        identity=identity,
        sessions=sessions,
        features=features,
        object_storage_adapter=None,
    )
    # --- Phase 2: domain layer -----------------------------------------------
    domains = _build_domain_layer(
        store=store, permissions=permissions, events=events, audit=audit
    )

    # --- Phase 3: context & memory engine ------------------------------------
    context_engine = build_context_engine(
        store=store, permissions=permissions, events=events,
        context_service=context, domains=domains,
    )
    # Cached grounded context is invalidated when the underlying entity changes.
    context_engine.cache.attach_to_bus(bus)

    # --- Phase 4: AI control plane -------------------------------------------
    # Result-processor sinks let validated AI outputs flow into the CRM/memory
    # WITHOUT the control plane importing those domains directly. Each sink is
    # best-effort and permission-guarded.
    def _lead_score_sink(sctx, lead_id: str, output: dict) -> None:
        scores = {
            k: output[k]
            for k in ("lead_score", "intent_score", "fit_score", "engagement_score")
            if k in output
        }
        if scores and sctx.has_permission(Permission.EDIT_LEADS.value):
            domains.leads.apply_scores(sctx, lead_id, scores, source="ai")

    def _memory_sink(sctx, key: str, value) -> None:
        if sctx.has_permission(Permission.WRITE_MEMORY.value):
            memory.write(sctx, key, value, reason="ai result")

    control_plane = build_control_plane(
        store=store, permissions=permissions, events=events, audit=audit, config=config,
        context=context, timeline=domains.timeline,
        lead_score_sink=_lead_score_sink, memory_sink=_memory_sink,
        request_builder=context_engine.requests,
    )
    # Bridge control-plane events to the realtime WebSocket hub.
    control_plane.realtime.attach_to_bus(bus)

    # --- Phase 5: execution operating system ---------------------------------
    # The Execution OS orchestrates every business action as an execution,
    # dispatching AI work to the Phase 4 control plane and CRM work to the Phase 2
    # domains via typed handlers.
    execution_os = build_execution_os(
        store=store, permissions=permissions, events=events, audit=audit, config=config,
        ai=build_control_plane_sdk(control_plane), domains=domains,
    )
    # Event-triggered automations react to domain events on the bus.
    execution_os.trigger_engine.attach_to_bus(bus)

    # --- Phase 6: sales intelligence platform --------------------------------
    # The versioned intelligence backbone. Reuses the Phase 2 relationship engine
    # + timeline and the Phase 3 graph service; the research orchestrator can
    # dispatch through the Phase 5 execution OS.
    sales_intelligence = build_sales_intelligence(
        store=store, permissions=permissions, events=events, domains=domains,
        graph=context_engine.graph, execution_os=build_execution_os_sdk(execution_os),
    )
    # Cached unified intelligence is invalidated when any intelligence changes.
    sales_intelligence.cache.attach_to_bus(bus)

    # --- Phase 8: enterprise platform ----------------------------------------
    # Observability, unified cache, secrets, billing, data protection, enterprise
    # search, background jobs, and platform health/analytics. Built last so it can
    # observe and administer everything beneath it; reuses the Phase 4 health
    # monitor and the existing SDK facades rather than duplicating them.
    platform = build_platform(
        store=store, permissions=permissions, audit=audit, config=config,
        secret_master_key=settings.jwt_secret,
        health_monitor=control_plane.health,
        domains=domains,
        context_engine=context_engine,
        control_plane_sdk=build_control_plane_sdk(control_plane),
        execution_os=build_execution_os_sdk(execution_os),
        intelligence=build_intelligence_sdk(sales_intelligence),
    )

    sdk = build_sdk(
        registry, domains=domains, control_plane=control_plane,
        context_engine=context_engine, execution_os=execution_os,
        sales_intelligence=sales_intelligence, platform=platform,
    )

    logger.info(
        "AMBR kernel built (env=%s, storage=%s, event_bus=%s, domains=on, context_engine=on, "
        "ai_control_plane=on, execution_os=on, sales_intelligence=on, platform=on)",
        settings.environment,
        settings.storage_mode,
        settings.event_bus_mode,
    )
    return Kernel(
        settings=settings, sdk=sdk, services=registry, store=store,
        domains=domains, context_engine=context_engine, control_plane=control_plane,
        execution_os=execution_os, sales_intelligence=sales_intelligence, platform=platform,
    )
