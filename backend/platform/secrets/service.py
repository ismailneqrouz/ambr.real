"""Secret service.

Secrets are tenant-owned but carry a **scope** that governs visibility inside the
tenant. The generic repository only knows binary tenant/workspace isolation, so
the scope semantics live here (the layer that owns the `scope` concept):

* ``WORKSPACE``     — visible only inside the workspace it was created in.
* ``ORGANIZATION``  — visible only inside the creating organization.
* ``TENANT``        — visible across the whole tenant.

Every read (name lookup, ``list_metadata``, ``reveal``, ``delete``) applies
this scope filter, so a workspace-scoped secret can never be listed, revealed, or
rotated from a sibling workspace in the same tenant.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Optional

from backend.core.context import RequestContext
from backend.core.errors import NotFoundError
from backend.core.ids import new_id
from backend.models.base import TenantScopedEntity
from backend.platform.secrets.encryptor import Encryptor
from backend.repositories.base import InMemoryStore, TenantScopedRepository
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.permission_service import PermissionService


class SecretScope(str, Enum):
    WORKSPACE = "workspace"
    ORGANIZATION = "organization"
    TENANT = "tenant"


@dataclass
class SecretRecord(TenantScopedEntity):
    name: str = ""                     # e.g. "openai_api_key"
    provider: str = ""                 # e.g. "openai"
    scope: SecretScope = SecretScope.WORKSPACE
    ciphertext: str = ""               # encrypted value (never returned raw)
    last4: str = ""                    # last 4 chars for identification
    rotated_at: Optional[str] = None

    def to_metadata(self) -> dict[str, Any]:
        """Safe, redacted view for the API/frontend — no plaintext, no ciphertext."""
        return {
            "id": self.id, "name": self.name, "provider": self.provider,
            "scope": self.scope.value, "hint": f"••••{self.last4}",
            "created_by": self.created_by, "created_at": self.created_at.isoformat(),
            "rotated_at": self.rotated_at,
        }


class _SecretRepository(TenantScopedRepository[SecretRecord]):
    collection_name = "platform_secrets"
    workspace_scoped = False  # tenant-wide store; scope isolation applied by the service


class SecretService:
    def __init__(
        self,
        *,
        store: InMemoryStore,
        encryptor: Encryptor,
        permissions: PermissionService,
        audit: AuditService,
    ) -> None:
        self._repo = _SecretRepository(store)
        self._encryptor = encryptor
        self._permissions = permissions
        self._audit = audit

    # --- scope isolation ------------------------------------------------------

    @staticmethod
    def _scope_filter(ctx: RequestContext) -> Callable[[SecretRecord], bool]:
        """Predicate: is a secret visible in the caller's current scope?

        The repository has already narrowed to the tenant; this enforces the
        finer workspace/organization boundary a secret's scope demands.
        """
        ws = ctx.workspace_id
        org = ctx.organization_id

        def visible(s: SecretRecord) -> bool:
            if s.scope == SecretScope.TENANT:
                return True
            if s.scope == SecretScope.ORGANIZATION:
                return org is not None and s.organization_id == org
            # WORKSPACE (default): must match the active workspace exactly.
            return ws is not None and s.workspace_id == ws

        return visible

    def _find_by_name(self, ctx: RequestContext, name: str) -> Optional[SecretRecord]:
        visible = self._scope_filter(ctx)
        return next(
            (s for s in self._repo.list(ctx) if s.name == name and visible(s)), None
        )

    # --- operations -----------------------------------------------------------

    def put(
        self,
        ctx: RequestContext,
        *,
        name: str,
        value: str,
        provider: str = "",
        scope: SecretScope = SecretScope.WORKSPACE,
    ) -> SecretRecord:
        self._permissions.require(ctx, Permission.MANAGE_SECRETS.value)
        existing = self._find_by_name(ctx, name)
        ciphertext = self._encryptor.encrypt(value)
        last4 = value[-4:] if len(value) >= 4 else "****"
        if existing:
            existing.ciphertext = ciphertext
            existing.last4 = last4
            existing.provider = provider or existing.provider
            existing.rotated_at = datetime.now(timezone.utc).isoformat()
            saved = self._repo.save(existing, ctx)
            action = "secret.rotated"
        else:
            # Stamp the workspace for workspace-scoped secrets (the repository does
            # not, since the collection is tenant-wide). organization_id is stamped
            # by the repository on create; it drives ORGANIZATION-scope visibility.
            record = SecretRecord(
                id=new_id("secret"), name=name, provider=provider, scope=scope,
                ciphertext=ciphertext, last4=last4,
            )
            if scope == SecretScope.WORKSPACE:
                record.workspace_id = ctx.require_workspace()
            saved = self._repo.create(record, ctx)
            action = "secret.created"
        self._audit.record(ctx, action=action, target_type="secret", target_id=saved.id, new_value={"name": name})
        return saved

    def list_metadata(self, ctx: RequestContext) -> list[dict[str, Any]]:
        self._permissions.require(ctx, Permission.MANAGE_SECRETS.value)
        visible = self._scope_filter(ctx)
        return [s.to_metadata() for s in self._repo.list(ctx) if visible(s)]

    def reveal(self, ctx: RequestContext, name: str) -> str:
        """Decrypt a secret for a trusted server-side caller. Audited. Never routed
        to the frontend — only the integration platform uses this."""
        self._permissions.require(ctx, Permission.MANAGE_SECRETS.value)
        record = self._find_by_name(ctx, name)
        if not record:
            raise NotFoundError(f"secret '{name}' not found")
        self._audit.record(ctx, action="secret.revealed", target_type="secret", target_id=record.id)
        return self._encryptor.decrypt(record.ciphertext)

    def delete(self, ctx: RequestContext, name: str) -> None:
        self._permissions.require(ctx, Permission.MANAGE_SECRETS.value)
        record = self._find_by_name(ctx, name)
        if record:
            self._repo.remove(record.id, ctx)
            self._audit.record(ctx, action="secret.deleted", target_type="secret", target_id=record.id)
