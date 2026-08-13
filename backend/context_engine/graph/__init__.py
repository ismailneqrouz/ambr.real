"""Graph Abstraction — query layer over the Phase 2 RelationshipEngine.

Answers graph questions (neighbors, typed relations, bounded subgraph traversal)
that ground an entity in its business network: a lead → its company → other
contacts → open deals. Tenant/workspace scoped (the underlying engine enforces
it). Maps onto Neo4j later behind the same query surface.
"""

from backend.context_engine.graph.graph_service import GraphService, Subgraph

__all__ = ["GraphService", "Subgraph"]
