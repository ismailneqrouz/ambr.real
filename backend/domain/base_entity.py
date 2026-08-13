"""DomainEntity — the universal business object shape (Part 2).

Extends the Phase 1 `TenantScopedEntity` (which already provides id, tenant_id,
organization_id, workspace_id, created_by, timestamps, visibility, permissions)
with the three fields every domain object also needs:

* `version`  — optimistic version, bumped on every mutation (versioning support)
* `status`   — the current lifecycle state (governed by a StateMachine)
* `metadata` — provenance/trust block (EntityMetadata)

Concrete domain models subclass this and add their own fields. They never
re-declare isolation or audit columns — those are inherited and enforced by the
repository layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from backend.domain.metadata import EntityMetadata
from backend.models.base import TenantScopedEntity


@dataclass
class DomainEntity(TenantScopedEntity):
    version: int = 1
    status: str = ""  # concrete default supplied by each domain's initial state
    metadata: EntityMetadata = field(default_factory=EntityMetadata)

    def bump_version(self) -> None:
        self.version += 1
        self.touch()
