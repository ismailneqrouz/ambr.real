"""Neo4j graph adapter surface (prepared).

Backs the relationship graph: organization hierarchies, account/contact maps,
and agent-execution DAGs. Isolation is enforced by tagging every node with a
`tenant_id` property and scoping all Cypher with a `WHERE n.tenant_id = $tenant`
predicate (and, ideally, per-tenant databases at scale).
"""

from __future__ import annotations


class Neo4jConnectionConfig:
    def __init__(self, uri: str, user: str, password: str) -> None:
        self.uri = uri
        self.user = user
        self.password = password


class Neo4jAdapter:
    def __init__(self, config: Neo4jConnectionConfig) -> None:
        self.config = config

    async def connect(self) -> None:  # pragma: no cover - stub
        raise NotImplementedError(
            "Neo4jAdapter is prepared but not implemented in the foundation phase"
        )
