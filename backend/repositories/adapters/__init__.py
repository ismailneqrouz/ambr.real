"""Real-datastore adapters (prepared, not yet wired).

Each module here declares the connection/adapter surface for a production
datastore and leaves the concrete implementation for the infrastructure phase.
They intentionally raise on use so that accidentally selecting `external` storage
mode before an adapter is implemented fails loudly rather than silently losing
data.

The mapping of concern -> datastore:

* Postgres      -> relational entities (tenants, users, leads, sessions, audit)
* Neo4j         -> the relationship graph (org structure, account maps, agent DAGs)
* Vector DB     -> embeddings for the Memory Foundation and knowledge retrieval
* Redis         -> caching, rate-limit counters, ephemeral session hot-state
* Object Storage-> large artifacts (call recordings, generated video, exports)
"""
