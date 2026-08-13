"""DomainRepository — workspace-scoped storage for domain entities.

A thin specialization of the Phase 1 `TenantScopedRepository`. All domain objects
are workspace-scoped (they belong to an operational environment), so isolation
filtering by tenant + workspace is automatic and inherited. Each concrete domain
binds only its `collection_name`.
"""

from __future__ import annotations

from typing import TypeVar

from backend.domain.base_entity import DomainEntity
from backend.repositories.base import TenantScopedRepository

E = TypeVar("E", bound=DomainEntity)


class DomainRepository(TenantScopedRepository[E]):
    workspace_scoped = True
