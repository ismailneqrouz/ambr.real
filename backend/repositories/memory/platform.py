"""In-memory platform repositories: session, event, audit.

Sessions are workspace-scoped tenant entities. Events and audit records are
append-only logs keyed by tenant (and filterable by workspace); they are not
mutated after creation, so they use dedicated append/list APIs rather than the
generic CRUD repository.
"""

from __future__ import annotations

import copy
import threading

from backend.models import AuditRecord, Event, Session
from backend.repositories.base import InMemoryStore, TenantScopedRepository


class InMemorySessionRepository(TenantScopedRepository[Session]):
    collection_name = "sessions"
    workspace_scoped = True


class InMemoryEventRepository:
    """Append-only event log. Ordered by insertion; filterable per tenant."""

    def __init__(self, store: InMemoryStore) -> None:
        self._store = store
        self._lock = threading.RLock()
        self._events: list[Event] = []

    def append(self, event: Event) -> Event:
        with self._lock:
            self._events.append(copy.deepcopy(event))
        return event

    def list_for_tenant(self, tenant_id: str, *, limit: int = 100) -> list[Event]:
        with self._lock:
            matched = [copy.deepcopy(e) for e in self._events if e.tenant_id == tenant_id]
        return matched[-limit:]

    def list_all(self, *, limit: int = 1000) -> list[Event]:
        with self._lock:
            return [copy.deepcopy(e) for e in self._events[-limit:]]


class InMemoryAuditRepository:
    """Append-only compliance trail."""

    def __init__(self, store: InMemoryStore) -> None:
        self._store = store
        self._lock = threading.RLock()
        self._records: list[AuditRecord] = []

    def append(self, record: AuditRecord) -> AuditRecord:
        with self._lock:
            self._records.append(copy.deepcopy(record))
        return record

    def list_for_tenant(self, tenant_id: str, *, limit: int = 100) -> list[AuditRecord]:
        with self._lock:
            matched = [
                copy.deepcopy(r) for r in self._records if r.tenant_id == tenant_id
            ]
        return matched[-limit:]
