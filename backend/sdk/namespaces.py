"""SDK namespaces.

Each namespace is a thin, intention-revealing wrapper over one service. They add
no business logic — they exist to give AMBR a single vocabulary and to decouple
callers from concrete service classes. Every method takes an explicit
`RequestContext` so calls are auditable and never rely on hidden global state
(the ambient context var exists as a convenience for logging, not for auth).
"""

from __future__ import annotations

from typing import Any, Optional

from backend.core.context import RequestContext
from backend.models.base import TenantScopedEntity
from backend.services.audit_service import AuditService
from backend.services.auth_service import AuthService
from backend.services.configuration_service import ConfigScope, ConfigurationService
from backend.services.context_service import ContextBundle, ContextService
from backend.services.event_service import EventService
from backend.services.execution_service import ExecutionService
from backend.services.feature_flag_service import Feature, FeatureFlagService
from backend.services.identity_service import IdentityService
from backend.services.memory_service import MemoryService
from backend.services.notification_service import NotificationService
from backend.services.permission_service import PermissionService
from backend.services.session_service import SessionService


class AuthNamespace:
    def __init__(self, service: AuthService) -> None:
        self._s = service

    def authenticate(self, *, tenant_id: str, email: str, password: str):
        return self._s.authenticate(tenant_id=tenant_id, email=email, password=password)

    def context_from_token(self, request_id: str, token: str) -> RequestContext:
        return self._s.build_context_from_token(request_id, token)

    # --- credentials / tokens / 2-step verification (TOTP) -------------------
    def verify_credentials(self, *, tenant_id: str, email: str, password: str):
        return self._s.verify_credentials(tenant_id=tenant_id, email=email, password=password)

    def issue_access_token(self, user, tenant_id: str) -> str:
        return self._s.issue_access_token(user, tenant_id)

    def issue_mfa_challenge(self, user, tenant_id: str) -> str:
        return self._s.issue_mfa_challenge(user, tenant_id)

    def complete_mfa_login(self, mfa_token: str, code: str):
        return self._s.complete_mfa_login(mfa_token, code)

    def setup_totp(self, ctx: RequestContext, user_id: str):
        return self._s.setup_totp(ctx, user_id)

    def enable_totp(self, ctx: RequestContext, user_id: str, code: str) -> bool:
        return self._s.enable_totp(ctx, user_id, code)

    def disable_totp(self, ctx: RequestContext, user_id: str, code: str) -> bool:
        return self._s.disable_totp(ctx, user_id, code)


class PermissionsNamespace:
    def __init__(self, service: PermissionService) -> None:
        self._s = service

    def check(
        self, ctx: RequestContext, permission: str, *, resource: Optional[TenantScopedEntity] = None
    ) -> bool:
        return self._s.check(ctx, permission, resource=resource)

    def require(
        self, ctx: RequestContext, permission: str, *, resource: Optional[TenantScopedEntity] = None
    ) -> None:
        self._s.require(ctx, permission, resource=resource)


class ConfigNamespace:
    def __init__(self, service: ConfigurationService) -> None:
        self._s = service

    def get(self, ctx: RequestContext, key: str, default: Any = None) -> Any:
        return self._s.get(ctx, key, default)

    def effective(self, ctx: RequestContext) -> dict[str, Any]:
        return self._s.get_effective(ctx)

    def set(self, ctx: RequestContext, *, scope: ConfigScope, key: str, value: Any) -> None:
        self._s.set(ctx, scope=scope, key=key, value=value)


class EventsNamespace:
    def __init__(self, service: EventService) -> None:
        self._s = service

    def publish(self, ctx: RequestContext, event_type: str, payload: Optional[dict] = None):
        return self._s.publish(ctx, event_type, payload)

    def subscribe(self, event_type: str, handler) -> None:
        self._s.subscribe(event_type, handler)


class AuditNamespace:
    def __init__(self, service: AuditService) -> None:
        self._s = service

    def record(self, ctx: RequestContext, **kwargs):
        return self._s.record(ctx, **kwargs)

    def recent(self, ctx: RequestContext, *, limit: int = 100):
        return self._s.list_recent(ctx, limit=limit)


class ContextNamespace:
    def __init__(self, service: ContextService) -> None:
        self._s = service

    def build(self, ctx: RequestContext) -> ContextBundle:
        return self._s.build_bundle(ctx)


class MemoryNamespace:
    def __init__(self, service: MemoryService) -> None:
        self._s = service

    def read(self, ctx: RequestContext, key: str) -> Any:
        return self._s.read(ctx, key)

    def write(self, ctx: RequestContext, key: str, value: Any, *, reason: str = "") -> None:
        self._s.write(ctx, key, value, reason=reason)

    def promote_from_session(self, ctx: RequestContext, *, session_temporary_context: dict, keys: list[str]):
        self._s.promote_from_session(
            ctx, session_temporary_context=session_temporary_context, keys=keys
        )


class NotificationsNamespace:
    def __init__(self, service: NotificationService) -> None:
        self._s = service

    def notify(self, ctx: RequestContext, **kwargs):
        return self._s.notify(ctx, **kwargs)

    def list(self, ctx: RequestContext, *, unread_only: bool = False):
        return self._s.list_for_actor(ctx, unread_only=unread_only)

    def mark_read(self, ctx: RequestContext, notification_id: str) -> None:
        self._s.mark_read(ctx, notification_id)


class ExecutionNamespace:
    def __init__(self, service: ExecutionService) -> None:
        self._s = service

    def execute_agent(self, ctx: RequestContext, *, agent_type: str, inputs: dict) -> str:
        return self._s.execute_agent(ctx, agent_type=agent_type, inputs=inputs)

    def launch_workflow(self, ctx: RequestContext, *, workflow_type: str, inputs: dict) -> str:
        return self._s.launch_workflow(ctx, workflow_type=workflow_type, inputs=inputs)


class IdentityNamespace:
    def __init__(self, service: IdentityService) -> None:
        self._s = service

    def __getattr__(self, item):
        # Identity has a broad surface; expose it directly to avoid boilerplate
        # while still routing through the SDK object.
        return getattr(self._s, item)


class SessionsNamespace:
    def __init__(self, service: SessionService) -> None:
        self._s = service

    def start(self, ctx: RequestContext, *, kind: str = "web"):
        return self._s.start(ctx, kind=kind)

    def get(self, ctx: RequestContext, session_id: str):
        return self._s.get(ctx, session_id)

    def touch(self, ctx: RequestContext, session_id: str):
        return self._s.touch(ctx, session_id)

    def close(self, ctx: RequestContext, session_id: str) -> None:
        self._s.close(ctx, session_id)

    def set_temporary_context(self, ctx: RequestContext, session_id: str, key: str, value: Any):
        return self._s.set_temporary_context(ctx, session_id, key, value)


class FeaturesNamespace:
    def __init__(self, service: FeatureFlagService) -> None:
        self._s = service

    def is_enabled(self, ctx: RequestContext, feature: Feature) -> bool:
        return self._s.is_enabled(ctx, feature)

    def require(self, ctx: RequestContext, feature: Feature) -> None:
        self._s.require(ctx, feature)

    def set_workspace_override(self, ctx: RequestContext, feature: Feature, *, workspace_id: str, enabled: bool):
        self._s.set_workspace_override(ctx, feature, workspace_id=workspace_id, enabled=enabled)

    def set_default(self, ctx: RequestContext, feature: Feature, *, enabled: bool) -> None:
        self._s.set_default(ctx, feature, enabled=enabled)

    def add_beta_user(self, ctx: RequestContext, feature: Feature, *, user_id: str) -> None:
        self._s.add_beta_user(ctx, feature, user_id=user_id)


class StorageNamespace:
    """Brokered access to object storage (signed URLs) — prepared.

    The frontend never receives raw storage paths; it asks the SDK for a signed
    URL after a permission check. The concrete adapter is bound in a later phase.
    """

    def __init__(self, object_storage_adapter=None) -> None:
        self._adapter = object_storage_adapter

    def is_available(self) -> bool:
        return self._adapter is not None
