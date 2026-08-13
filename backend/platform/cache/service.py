"""Unified cache service."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional, Protocol

from backend.core.context import RequestContext
from backend.platform.observability.metrics import MetricsRegistry


class CacheLayer(str, Enum):
    REQUEST = "l1_request"
    WORKSPACE = "l2_workspace"
    CONTEXT = "l3_context"
    KNOWLEDGE = "l4_knowledge"
    SEMANTIC = "l5_semantic"
    EXECUTION = "l6_execution"
    FRONTEND = "l7_frontend"


# Default TTL per layer (seconds).
_LAYER_TTL = {
    CacheLayer.REQUEST: 5,
    CacheLayer.WORKSPACE: 300,
    CacheLayer.CONTEXT: 60,
    CacheLayer.KNOWLEDGE: 600,
    CacheLayer.SEMANTIC: 120,
    CacheLayer.EXECUTION: 30,
    CacheLayer.FRONTEND: 60,
}


@dataclass
class _Entry:
    value: Any
    expires_at: float
    version: str


class CacheBackend(Protocol):
    def get(self, key: str) -> Optional[_Entry]: ...
    def set(self, key: str, entry: _Entry) -> None: ...
    def delete(self, key: str) -> None: ...
    def delete_prefix(self, prefix: str) -> int: ...


class InMemoryCacheBackend:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._store: dict[str, _Entry] = {}

    def get(self, key: str) -> Optional[_Entry]:
        with self._lock:
            return self._store.get(key)

    def set(self, key: str, entry: _Entry) -> None:
        with self._lock:
            self._store[key] = entry

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def delete_prefix(self, prefix: str) -> int:
        with self._lock:
            keys = [k for k in self._store if k.startswith(prefix)]
            for k in keys:
                del self._store[k]
        return len(keys)


class CacheService:
    def __init__(self, *, backend: Optional[CacheBackend] = None, metrics: Optional[MetricsRegistry] = None) -> None:
        self._backend = backend or InMemoryCacheBackend()
        self._metrics = metrics
        # Per-(tenant,workspace,layer) version tag for wholesale invalidation.
        self._versions: dict[str, str] = {}
        self._lock = threading.RLock()

    # --- keying (tenant/workspace isolation is structural) -------------------

    def _scope(self, ctx: RequestContext, layer: CacheLayer) -> str:
        tenant = ctx.require_tenant()
        workspace = ctx.workspace_id or "-"
        return f"{layer.value}:{tenant}:{workspace}"

    def _version(self, scope: str) -> str:
        with self._lock:
            return self._versions.get(scope, "v1")

    def _full_key(self, scope: str, key: str) -> str:
        return f"{scope}:{self._version(scope)}:{key}"

    # --- operations -----------------------------------------------------------

    def get(self, ctx: RequestContext, layer: CacheLayer, key: str) -> Optional[Any]:
        scope = self._scope(ctx, layer)
        entry = self._backend.get(self._full_key(scope, key))
        hit = entry is not None and entry.expires_at >= time.time()
        if self._metrics:
            self._metrics.increment("cache_requests_total", labels={"layer": layer.value, "result": "hit" if hit else "miss"})
        if not entry:
            return None
        if entry.expires_at < time.time():
            self._backend.delete(self._full_key(scope, key))
            return None
        return entry.value

    def set(self, ctx: RequestContext, layer: CacheLayer, key: str, value: Any, *, ttl: Optional[int] = None) -> None:
        scope = self._scope(ctx, layer)
        ttl = ttl if ttl is not None else _LAYER_TTL[layer]
        self._backend.set(
            self._full_key(scope, key),
            _Entry(value=value, expires_at=time.time() + ttl, version=self._version(scope)),
        )

    def get_or_set(self, ctx: RequestContext, layer: CacheLayer, key: str, factory, *, ttl: Optional[int] = None) -> Any:
        cached = self.get(ctx, layer, key)
        if cached is not None:
            return cached
        value = factory()
        self.set(ctx, layer, key, value, ttl=ttl)
        return value

    def invalidate(self, ctx: RequestContext, layer: CacheLayer, key: str) -> None:
        self._backend.delete(self._full_key(self._scope(ctx, layer), key))

    def invalidate_layer(self, ctx: RequestContext, layer: CacheLayer) -> None:
        """Wholesale invalidation by bumping the scope's version tag (O(1))."""
        scope = self._scope(ctx, layer)
        with self._lock:
            current = self._versions.get(scope, "v1")
            self._versions[scope] = f"v{int(current[1:]) + 1}"

    def stats(self, ctx: RequestContext) -> dict[str, Any]:
        snap = self._metrics.snapshot() if self._metrics else {"counters": {}}
        return {"layers": [l.value for l in CacheLayer], "counters": snap.get("counters", {})}
