"""Storage abstraction layer.

Business logic depends on the *interfaces* in this package, never on a concrete
datastore. The `memory/` adapters back the foundation phase; the `adapters/`
package holds the real Postgres / Neo4j / Vector / Redis / ObjectStorage
implementations (stubbed here). Swapping storage is a wiring change in
`bootstrap.py` — no service code changes.

Isolation is enforced in `base.InMemoryRepository` (and must be mirrored in every
future adapter): reads and writes are transparently filtered by the active
context's tenant and workspace. There is deliberately no `get_all()` without a
context.
"""
