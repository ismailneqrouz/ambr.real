"""Context & Memory engine events."""

from __future__ import annotations


class ContextEvents:
    MEMORY_REMEMBERED = "context.memory.remembered"
    MEMORY_FORGOTTEN = "context.memory.forgotten"
    KNOWLEDGE_INDEXED = "context.knowledge.indexed"
    CONTEXT_BUILT = "context.built"
    CONTEXT_CACHE_INVALIDATED = "context.cache.invalidated"
