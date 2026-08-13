"""PostgreSQL adapter surface (prepared).

The production relational store. When implemented, tenant isolation should be
enforced twice: in application code (mirroring `TenantScopedRepository`) AND via
Postgres Row-Level Security policies keyed on a `SET app.tenant_id` per
connection — defence in depth, so an application bug cannot leak across tenants.
"""

from __future__ import annotations

from typing import Any


class PostgresConnectionConfig:
    def __init__(self, dsn: str, *, pool_min: int = 2, pool_max: int = 20) -> None:
        self.dsn = dsn
        self.pool_min = pool_min
        self.pool_max = pool_max


class PostgresAdapter:
    """Connection/pool holder. Concrete repositories will build on this.

    Not implemented in the foundation phase — the in-memory adapters are the
    active binding. Selecting `AMBR_STORAGE_MODE=external` before this is done
    raises, by design.
    """

    def __init__(self, config: PostgresConnectionConfig) -> None:
        self.config = config

    async def connect(self) -> None:  # pragma: no cover - stub
        raise NotImplementedError(
            "PostgresAdapter is prepared but not implemented in the foundation phase"
        )

    async def execute(self, query: str, *params: Any) -> Any:  # pragma: no cover - stub
        raise NotImplementedError
