"""Multi-level cache (Part 8).

One `CacheService` exposing named layers (request / workspace / context /
knowledge / semantic / execution / frontend). Every key is namespaced by tenant +
workspace so a cache read can never cross an isolation boundary, entries carry a
TTL and an optional version tag (bump the version to invalidate a whole class),
and hit/miss ratios are recorded to the metrics registry.

This is the shared primitive the Phase 3 context cache and Phase 6 intelligence
cache can migrate onto — the Part 1/22 "extract shared services / reduce
duplication" improvement made concrete. The backing store is swappable (in-memory
today; a Redis adapter implements the same `CacheBackend` interface).
"""

from backend.platform.cache.service import CacheBackend, CacheLayer, CacheService, InMemoryCacheBackend

__all__ = ["CacheService", "CacheLayer", "CacheBackend", "InMemoryCacheBackend"]
