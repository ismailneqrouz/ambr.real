"""AI Request Builder.

Shapes a `GroundedContext` into a flat grounding dict keyed the way agents
declare their `required_context` (e.g. "account", "contacts", "deals", "timeline",
"memories", "knowledge", "config"). The Phase 4 Context Firewall then keeps only
the keys a given agent asked for and redacts PII. This builder performs NO
reasoning — it selects and structures existing context.
"""

from __future__ import annotations

from typing import Any, Optional

from backend.context_engine.builder.context_builder import ContextBuilder
from backend.core.context import RequestContext

# Map a subject's business type to the context key an agent would name it by.
_ACCOUNT_TYPES = {"company", "client"}


class AIRequestBuilder:
    def __init__(self, *, context_builder: ContextBuilder) -> None:
        self._builder = context_builder

    def build_grounding(
        self,
        ctx: RequestContext,
        *,
        entity_type: str,
        entity_id: str,
        query: Optional[str] = None,
        depth: int = 1,
    ) -> dict[str, Any]:
        grounded = self._builder.build(
            ctx, entity_type=entity_type, entity_id=entity_id, query=query, depth=depth
        )

        grounding: dict[str, Any] = {
            "config": grounded.base.get("config", {}),
            "enabled_features": grounded.base.get("enabled_features", []),
            # The subject entity is exposed both generically and by its type name.
            "subject": grounded.subject,
            entity_type: grounded.subject,
            "timeline": grounded.timeline,
            "memories": grounded.memories,
            "knowledge": grounded.knowledge,
            "graph": grounded.graph,
        }

        # Expose related entities under intuitive keys agents declare.
        for rel_type, items in grounded.related.items():
            if rel_type in _ACCOUNT_TYPES:
                grounding.setdefault("account", items[0] if items else {})
            grounding[_plural(rel_type)] = items

        return grounding


def _plural(entity_type: str) -> str:
    if entity_type.endswith("y"):
        return entity_type[:-1] + "ies"
    return entity_type + "s"
