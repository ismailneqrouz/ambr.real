"""Redis adapter surface (prepared).

Backs caching (Part 1 caching hooks), rate-limit counters (Part 1 rate limiting),
and ephemeral session hot-state. Keys are always prefixed with the tenant id
(`t:{tenant_id}:...`) so a flush or scan cannot cross tenants.
"""

from __future__ import annotations

from typing import Optional


class RedisConnectionConfig:
    def __init__(self, url: str) -> None:
        self.url = url


class RedisAdapter:
    def __init__(self, config: RedisConnectionConfig) -> None:
        self.config = config

    async def get(self, key: str) -> Optional[str]:  # pragma: no cover - stub
        raise NotImplementedError(
            "RedisAdapter is prepared but not implemented in the foundation phase"
        )

    async def set(self, key: str, value: str, *, ttl_seconds: Optional[int] = None) -> None:  # pragma: no cover
        raise NotImplementedError

    async def incr(self, key: str) -> int:  # pragma: no cover - stub
        raise NotImplementedError
