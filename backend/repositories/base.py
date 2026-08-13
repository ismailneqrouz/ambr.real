"""Repository contracts and the isolation-enforcing in-memory base.

`Repository[T]` is the abstract contract every adapter honours. Two flavours:

* `Repository` — for global entities (Tenant) that have no parent scope.
* `TenantScopedRepository` — for everything owned by a customer. Its query
  methods *require* a RequestContext and transparently filter by tenant_id and
  (when the entity is workspace-scoped) workspace_id. Writes stamp the scope and
  reject any attempt to write across a boundary.

The in-memory implementation here is the reference for correctness. Every future
adapter (Postgres row-level security, Neo4j label scoping, etc.) must reproduce
exactly these guarantees.
"""

from __future__ import annotations

import copy
import threading
from typing import Callable, Generic, Iterable, Optional, TypeVar

from backend.core.context import RequestContext
from backend.core.errors import NotFoundError, TenantIsolationError
from backend.models.base import Entity, TenantScopedEntity

T = TypeVar("T", bound=Entity)
S = TypeVar("S", bound=TenantScopedEntity)


class InMemoryStore:
    """A thread-safe dict-of-dicts shared by the in-memory adapters.

    One store per process holds every collection. This mimics a single logical
    database so the memory adapters can enforce cross-collection isolation the
    same way a real DB would.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._collections: dict[str, dict[str, Entity]] = {}

    def collection(self, name: str) -> dict[str, Entity]:
        with self._lock:
            return self._collections.setdefault(name, {})

    @property
    def lock(self) -> threading.RLock:
        return self._lock

    def clear(self) -> None:
        with self._lock:
            self._collections.clear()


class Repository(Generic[T]):
    """Base repository for non-tenant-scoped entities (e.g. Tenant itself)."""

    collection_name: str = "entities"

    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def _collection(self) -> dict[str, Entity]:
        return self._store.collection(self.collection_name)

    def add(self, entity: T) -> T:
        with self._store.lock:
            self._collection()[entity.id] = copy.deepcopy(entity)
        return entity

    def get(self, entity_id: str) -> Optional[T]:
        with self._store.lock:
            found = self._collection().get(entity_id)
            return copy.deepcopy(found) if found else None  # type: ignore[return-value]

    def get_or_raise(self, entity_id: str) -> T:
        found = self.get(entity_id)
        if found is None:
            raise NotFoundError(f"{self.collection_name} {entity_id} not found")
        return found

    def update(self, entity: T) -> T:
        with self._store.lock:
            if entity.id not in self._collection():
                raise NotFoundError(f"{self.collection_name} {entity.id} not found")
            entity.touch()
            self._collection()[entity.id] = copy.deepcopy(entity)
        return entity

    def delete(self, entity_id: str) -> None:
        with self._store.lock:
            self._collection().pop(entity_id, None)

    def list_all_unscoped(self) -> list[T]:
        """Only valid for global entities. Intentionally absent on scoped repos."""
        with self._store.lock:
            return [copy.deepcopy(e) for e in self._collection().values()]  # type: ignore[misc]


class TenantScopedRepository(Repository[S], Generic[S]):
    """Repository that enforces tenant (and optionally workspace) isolation.

    Set `workspace_scoped = False` for entities that live at the tenant level
    (users, roles, organizations, workspaces themselves). Set it True (default)
    for operational entities (leads, sessions, campaigns...).
    """

    workspace_scoped: bool = True

    # --- isolation helpers ----------------------------------------------------

    def _assert_scope(self, entity: S, ctx: RequestContext) -> None:
        tenant = ctx.require_tenant()
        if entity.tenant_id != tenant:
            raise TenantIsolationError(
                "attempted to access an entity outside the active tenant",
                details={"expected_tenant": tenant, "found_tenant": entity.tenant_id},
            )
        if self.workspace_scoped:
            workspace = ctx.require_workspace()
            if entity.workspace_id != workspace:
                raise TenantIsolationError(
                    "attempted to access an entity outside the active workspace",
                    details={
                        "expected_workspace": workspace,
                        "found_workspace": entity.workspace_id,
                    },
                )

    def _in_scope(self, entity: S, ctx: RequestContext) -> bool:
        if entity.tenant_id != ctx.tenant_id:
            return False
        if self.workspace_scoped and entity.workspace_id != ctx.workspace_id:
            return False
        return True

    # --- writes ---------------------------------------------------------------

    def create(self, entity: S, ctx: RequestContext) -> S:
        """Stamp scope from context, then persist. Rejects mismatched scope."""
        tenant = ctx.require_tenant()
        # Stamp (or verify) tenant/workspace from the trusted context.
        if entity.tenant_id is None:
            entity.tenant_id = tenant
        if entity.tenant_id != tenant:
            raise TenantIsolationError("cannot create an entity for a different tenant")

        if self.workspace_scoped:
            workspace = ctx.require_workspace()
            if entity.workspace_id is None:
                entity.workspace_id = workspace
            if entity.workspace_id != workspace:
                raise TenantIsolationError(
                    "cannot create an entity in a different workspace"
                )

        # Stamp optional audit/scope fields only if the entity carries them.
        # Tenant-level entities (org/workspace/user/role) may omit some of these.
        if hasattr(entity, "created_by") and getattr(entity, "created_by") is None and ctx.actor:
            entity.created_by = ctx.actor.id
        if hasattr(entity, "organization_id") and getattr(entity, "organization_id") is None:
            entity.organization_id = ctx.organization_id

        with self._store.lock:
            self._collection()[entity.id] = copy.deepcopy(entity)
        return entity

    def save(self, entity: S, ctx: RequestContext) -> S:
        self._assert_scope(entity, ctx)
        with self._store.lock:
            if entity.id not in self._collection():
                raise NotFoundError(f"{self.collection_name} {entity.id} not found")
            entity.touch()
            self._collection()[entity.id] = copy.deepcopy(entity)
        return entity

    def remove(self, entity_id: str, ctx: RequestContext) -> None:
        entity = self.find_by_id(entity_id, ctx)
        if entity is None:
            return
        self._assert_scope(entity, ctx)  # redundant but explicit
        with self._store.lock:
            self._collection().pop(entity_id, None)

    # --- reads (always scoped) ------------------------------------------------

    def find_by_id(self, entity_id: str, ctx: RequestContext) -> Optional[S]:
        with self._store.lock:
            found = self._collection().get(entity_id)
        if found is None:
            return None
        if not self._in_scope(found, ctx):  # type: ignore[arg-type]
            # Do not leak existence across tenants: behave as "not found".
            return None
        return copy.deepcopy(found)  # type: ignore[return-value]

    def get_by_id_or_raise(self, entity_id: str, ctx: RequestContext) -> S:
        found = self.find_by_id(entity_id, ctx)
        if found is None:
            raise NotFoundError(f"{self.collection_name} {entity_id} not found")
        return found

    def list(
        self,
        ctx: RequestContext,
        *,
        predicate: Optional[Callable[[S], bool]] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> list[S]:
        """List entities within the active tenant/workspace only.

        There is no unscoped variant. `predicate` filters *within* the scope.
        """
        ctx.require_tenant()
        if self.workspace_scoped:
            ctx.require_workspace()
        with self._store.lock:
            candidates: Iterable[Entity] = list(self._collection().values())
        results: list[S] = []
        for entity in candidates:
            if not self._in_scope(entity, ctx):  # type: ignore[arg-type]
                continue
            if predicate and not predicate(entity):  # type: ignore[arg-type]
                continue
            results.append(copy.deepcopy(entity))  # type: ignore[arg-type]
        results.sort(key=lambda e: e.created_at)
        return results[offset : (offset + limit) if limit is not None else None]

    def count(self, ctx: RequestContext, *, predicate: Optional[Callable[[S], bool]] = None) -> int:
        return len(self.list(ctx, predicate=predicate))
