"""Generic domain service (Parts 1, 12, 13, 17).

Every CRM domain (company, contact, lead, deal, …) is independent but shares an
identical spine: permission-gated CRUD, lifecycle transitions validated by a
StateMachine, an event on every meaningful action, a timeline entry, and an audit
record. That spine lives here so each concrete service only declares *what makes
it different* (its model, states, permissions, event names) rather than
re-implementing plumbing twelve times.

This contains zero AI logic — it produces the structured, event-rich, versioned,
audited world the future Context Service and CrewAI agents will read.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Generic, Optional, TypeVar

from backend.core.context import RequestContext
from backend.domain.base_entity import DomainEntity
from backend.domain.base_repository import DomainRepository
from backend.domain.state_machine import StateMachine
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService

E = TypeVar("E", bound=DomainEntity)


@dataclass(frozen=True)
class DomainConfig:
    """Declarative description of a domain — the only thing that varies."""

    entity_type: str            # "lead", "deal", ... (used for timeline + relationships)
    state_machine: StateMachine
    perm_view: str
    perm_edit: str
    perm_delete: Optional[str] = None
    event_created: str = ""
    event_updated: str = ""
    event_state_changed: str = ""
    event_deleted: str = ""


class DomainService(Generic[E]):
    def __init__(
        self,
        *,
        config: DomainConfig,
        repository: DomainRepository[E],
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
        timeline: TimelineService,
    ) -> None:
        self.config = config
        self._repo = repository
        self._permissions = permissions
        self._events = events
        self._audit = audit
        self._timeline = timeline

    # --- helpers --------------------------------------------------------------

    def _has(self, ctx: RequestContext) -> Callable[[str], bool]:
        return lambda perm: self._permissions.check(ctx, perm)

    def _emit(self, ctx: RequestContext, event_type: str, entity: E, extra: Optional[dict] = None) -> None:
        if not event_type:
            return
        payload = {"id": entity.id, "entity_type": self.config.entity_type}
        if extra:
            payload.update(extra)
        self._events.publish(ctx, event_type, payload)

    # --- create ---------------------------------------------------------------

    def create(self, ctx: RequestContext, entity: E) -> E:
        self._permissions.require(ctx, self.config.perm_edit)
        # Establish lifecycle + versioning defaults from the state machine.
        if not entity.status:
            entity.status = self.config.state_machine.initial
        entity.version = 1
        created = self._repo.create(entity, ctx)

        self._emit(ctx, self.config.event_created, created)
        self._timeline.record(
            ctx, entity_type=self.config.entity_type, entity_id=created.id,
            event_type="created", metadata={"status": created.status},
        )
        self._audit.record(
            ctx, action=f"{self.config.entity_type}.created",
            target_type=self.config.entity_type, target_id=created.id,
            new_value={"status": created.status},
        )
        return created

    # --- read -----------------------------------------------------------------

    def get(self, ctx: RequestContext, entity_id: str) -> E:
        self._permissions.require(ctx, self.config.perm_view)
        return self._repo.get_by_id_or_raise(entity_id, ctx)

    def find(self, ctx: RequestContext, entity_id: str) -> Optional[E]:
        self._permissions.require(ctx, self.config.perm_view)
        return self._repo.find_by_id(entity_id, ctx)

    def list(
        self,
        ctx: RequestContext,
        *,
        predicate: Optional[Callable[[E], bool]] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> list[E]:
        self._permissions.require(ctx, self.config.perm_view)
        return self._repo.list(ctx, predicate=predicate, limit=limit, offset=offset)

    # --- update ---------------------------------------------------------------

    def update(
        self, ctx: RequestContext, entity_id: str, mutate: Callable[[E], None]
    ) -> E:
        self._permissions.require(ctx, self.config.perm_edit)
        entity = self._repo.get_by_id_or_raise(entity_id, ctx)
        before = {"version": entity.version, "status": entity.status}
        mutate(entity)
        entity.bump_version()
        saved = self._repo.save(entity, ctx)

        self._emit(ctx, self.config.event_updated, saved)
        self._timeline.record(
            ctx, entity_type=self.config.entity_type, entity_id=saved.id,
            event_type="updated", metadata={"version": saved.version},
        )
        self._audit.record(
            ctx, action=f"{self.config.entity_type}.updated",
            target_type=self.config.entity_type, target_id=saved.id,
            old_value=before, new_value={"version": saved.version, "status": saved.status},
        )
        return saved

    # --- lifecycle transition -------------------------------------------------

    def change_state(
        self, ctx: RequestContext, entity_id: str, target_state: str, *, reason: str = ""
    ) -> E:
        self._permissions.require(ctx, self.config.perm_view)
        entity = self._repo.get_by_id_or_raise(entity_id, ctx)
        source = entity.status

        self.config.state_machine.validate_transition(
            entity=entity, source=source, target=target_state, ctx=ctx,
            has_permission=self._has(ctx),
        )

        entity.status = target_state
        entity.bump_version()
        saved = self._repo.save(entity, ctx)

        self._emit(
            ctx, self.config.event_state_changed, saved,
            extra={"from": source, "to": target_state},
        )
        self._timeline.record(
            ctx, entity_type=self.config.entity_type, entity_id=saved.id,
            event_type="state_changed", metadata={"from": source, "to": target_state, "reason": reason},
        )
        self._audit.record(
            ctx, action=f"{self.config.entity_type}.state_changed",
            target_type=self.config.entity_type, target_id=saved.id,
            old_value=source, new_value=target_state, reason=reason,
        )
        return saved

    # --- delete ---------------------------------------------------------------

    def delete(self, ctx: RequestContext, entity_id: str) -> None:
        perm = self.config.perm_delete or self.config.perm_edit
        self._permissions.require(ctx, perm)
        self._remove(ctx, entity_id, reason="")

    def purge(self, ctx: RequestContext, entity_id: str, *, reason: str = "") -> bool:
        """Compliance erasure (GDPR right-to-be-forgotten).

        Authorized by ``MANAGE_DATA_PROTECTION`` — *not* the CRM delete/edit
        permission — because the authority to erase a data subject comes from the
        data-protection officer role, which is independent of CRM operational
        rights. Returns True if a record was removed, False if it did not exist
        (idempotent). Isolation is still enforced by the repository. Raised
        AuthorizationError is intentionally *not* swallowed by callers.
        """
        # Imported here to avoid a domain→security import at module load.
        from backend.security.permissions import Permission

        self._permissions.require(ctx, Permission.MANAGE_DATA_PROTECTION.value)
        if self._repo.find_by_id(entity_id, ctx) is None:
            return False
        self._remove(ctx, entity_id, reason=reason or "data-protection erasure")
        return True

    def _remove(self, ctx: RequestContext, entity_id: str, *, reason: str) -> None:
        entity = self._repo.get_by_id_or_raise(entity_id, ctx)
        self._repo.remove(entity_id, ctx)

        self._emit(ctx, self.config.event_deleted, entity)
        self._timeline.record(
            ctx, entity_type=self.config.entity_type, entity_id=entity_id,
            event_type="deleted",
        )
        self._audit.record(
            ctx, action=f"{self.config.entity_type}.deleted",
            target_type=self.config.entity_type, target_id=entity_id,
            reason=reason or None,
        )
