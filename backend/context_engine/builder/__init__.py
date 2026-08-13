"""Context Builder + AI Request Builder.

* `ContextBuilder` assembles a rich, entity-grounded `GroundedContext`: the
  subject entity, its business graph, recent timeline, relevant semantic
  memories, and relevant knowledge — cached and event-invalidated.
* `AIRequestBuilder` shapes that grounded context into the grounding object the
  AI Control Plane firewalls and packages. It is the "AI Request Builder" that
  feeds Phase 4; it performs NO reasoning — it selects and structures context.
"""

from backend.context_engine.builder.context_builder import ContextBuilder, GroundedContext
from backend.context_engine.builder.request_builder import AIRequestBuilder

__all__ = ["ContextBuilder", "GroundedContext", "AIRequestBuilder"]
