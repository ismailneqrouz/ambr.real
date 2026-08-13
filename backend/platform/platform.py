"""Platform aggregate + builder.

Composes the Phase 8 enterprise services and wires reuse of existing subsystems
(the Phase 4 health monitor, the Phase 2/3/5/6 SDK facades). Built last in the
composition root, so it can observe and administer everything beneath it.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.platform.analytics.service import PlatformAnalytics
from backend.platform.billing.service import BillingService
from backend.platform.cache.service import CacheService
from backend.platform.data_protection.service import DataProtectionService
from backend.platform.health.service import PlatformHealth
from backend.platform.jobs.registry import JobRegistry, register_default_jobs
from backend.platform.modules import ModuleRegistry
from backend.platform.observability.metrics import MetricsRegistry, get_metrics
from backend.platform.observability.tracing import Tracer, get_tracer
from backend.platform.search.service import SearchService
from backend.platform.secrets.encryptor import HmacStreamEncryptor
from backend.platform.secrets.service import SecretService
from backend.repositories.base import InMemoryStore
from backend.services.audit_service import AuditService
from backend.services.configuration_service import ConfigurationService
from backend.services.permission_service import PermissionService


@dataclass
class Platform:
    metrics: MetricsRegistry
    tracer: Tracer
    cache: CacheService
    secrets: SecretService
    billing: BillingService
    data_protection: DataProtectionService
    search: SearchService
    health: PlatformHealth
    analytics: PlatformAnalytics
    jobs: JobRegistry
    modules: ModuleRegistry


def build_platform(
    *,
    store: InMemoryStore,
    permissions: PermissionService,
    audit: AuditService,
    config: ConfigurationService,
    secret_master_key: str,
    health_monitor,               # Phase 4 HealthMonitor
    domains=None,                 # DomainSDK
    context_engine=None,          # ContextEngineSDK
    control_plane_sdk=None,       # ControlPlaneSDK
    execution_os=None,            # ExecutionOSSDK
    intelligence=None,            # IntelligenceSDK
) -> Platform:
    metrics = get_metrics()
    tracer = get_tracer()
    cache = CacheService(metrics=metrics)
    modules = ModuleRegistry()

    encryptor = HmacStreamEncryptor(secret_master_key)
    secrets = SecretService(store=store, encryptor=encryptor, permissions=permissions, audit=audit)
    billing = BillingService(permissions=permissions)
    data_protection = DataProtectionService(
        permissions=permissions, audit=audit, config=config, domains=domains, intelligence=intelligence
    )
    search = SearchService(permissions=permissions, cache=cache, domains=domains, context_engine=context_engine)
    health = PlatformHealth(permissions=permissions, health_monitor=health_monitor, module_registry=modules)
    analytics = PlatformAnalytics(
        permissions=permissions, metrics=metrics, execution_os=execution_os,
        control_plane_sdk=control_plane_sdk, domains=domains, audit=audit,
    )
    jobs = JobRegistry(permissions=permissions)
    register_default_jobs(jobs, metrics=metrics, health=health, cache=cache, context_engine=context_engine)

    return Platform(
        metrics=metrics, tracer=tracer, cache=cache, secrets=secrets, billing=billing,
        data_protection=data_protection, search=search, health=health, analytics=analytics,
        jobs=jobs, modules=modules,
    )
