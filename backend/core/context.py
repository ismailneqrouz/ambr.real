"""Request-scoped context.

`RequestContext` is the single object that flows through every layer of AMBR for
the lifetime of one request (or one background job). It is the enforcement point
for multi-tenancy: repositories refuse to run without it, and it carries the
identity, tenant, workspace, and permission set resolved by the middleware
pipeline.

Nothing in AMBR should read tenant/workspace identifiers from anywhere except a
`RequestContext`. This is deliberate — it makes cross-tenant data leaks a
structural impossibility rather than a code-review responsibility.
"""

from __future__ import annotations

import contextvars
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Optional

# A context variable so that deep call stacks (e.g. event handlers, repository
# adapters) can retrieve the active context without threading it through every
# signature. Middleware sets it; the SDK reads it.
_current_context: contextvars.ContextVar[Optional["RequestContext"]] = (
    contextvars.ContextVar("ambr_request_context", default=None)
)


@dataclass(frozen=True)
class Actor:
    """The authenticated principal behind a request.

    An actor may be a human user or a machine principal (service account, or an
    external CrewAI agent execution acting on behalf of a workspace).
    """

    id: str
    type: str  # "user" | "service" | "agent"
    email: Optional[str] = None
    display_name: Optional[str] = None


@dataclass(frozen=True)
class RequestContext:
    """Immutable, request-scoped execution context.

    Immutability is intentional: a service cannot accidentally mutate the tenant
    it is operating under mid-request. To derive a narrower context (e.g. when
    switching workspace during workspace selection) use `with_workspace`.
    """

    request_id: str
    timestamp: datetime
    tenant_id: Optional[str] = None
    organization_id: Optional[str] = None
    workspace_id: Optional[str] = None
    actor: Optional[Actor] = None
    permissions: frozenset[str] = field(default_factory=frozenset)
    session_id: Optional[str] = None
    # Free-form correlation metadata (source IP, user agent, api version...).
    metadata: dict = field(default_factory=dict)

    # --- Construction helpers -------------------------------------------------

    @classmethod
    def anonymous(cls, request_id: str) -> "RequestContext":
        """Context for an unauthenticated request (login, health checks)."""
        return cls(request_id=request_id, timestamp=datetime.now(timezone.utc))

    def with_actor(
        self,
        actor: Actor,
        tenant_id: str,
        organization_id: Optional[str] = None,
        permissions: Optional[frozenset[str]] = None,
    ) -> "RequestContext":
        return replace(
            self,
            actor=actor,
            tenant_id=tenant_id,
            organization_id=organization_id,
            permissions=permissions if permissions is not None else self.permissions,
        )

    def with_workspace(self, workspace_id: str) -> "RequestContext":
        return replace(self, workspace_id=workspace_id)

    def with_session(self, session_id: str) -> "RequestContext":
        return replace(self, session_id=session_id)

    def with_permissions(self, permissions: frozenset[str]) -> "RequestContext":
        return replace(self, permissions=permissions)

    # --- Guards ---------------------------------------------------------------

    @property
    def is_authenticated(self) -> bool:
        return self.actor is not None and self.tenant_id is not None

    def require_tenant(self) -> str:
        if not self.tenant_id:
            raise MissingContextError("tenant_id is required but not present in context")
        return self.tenant_id

    def require_workspace(self) -> str:
        if not self.workspace_id:
            raise MissingContextError(
                "workspace_id is required but not present in context"
            )
        return self.workspace_id

    def require_actor(self) -> Actor:
        if not self.actor:
            raise MissingContextError("an authenticated actor is required")
        return self.actor

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions

    def to_log_fields(self) -> dict:
        """Structured fields to attach to every log line for this request."""
        return {
            "request_id": self.request_id,
            "tenant_id": self.tenant_id,
            "workspace_id": self.workspace_id,
            "actor_id": self.actor.id if self.actor else None,
            "session_id": self.session_id,
        }


class MissingContextError(RuntimeError):
    """Raised when a required piece of context (tenant/workspace/actor) is absent.

    This is a programming/security error, not a user error — it means a code
    path tried to touch tenant data without establishing who it is acting for.
    """


# --- Ambient context access ---------------------------------------------------


def set_current_context(ctx: RequestContext) -> contextvars.Token:
    return _current_context.set(ctx)


def reset_current_context(token: contextvars.Token) -> None:
    _current_context.reset(token)


def get_current_context() -> RequestContext:
    ctx = _current_context.get()
    if ctx is None:
        raise MissingContextError(
            "no active RequestContext; this call must run inside the request pipeline"
        )
    return ctx


def try_get_current_context() -> Optional[RequestContext]:
    return _current_context.get()
