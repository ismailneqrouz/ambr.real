"""API boundary schemas (Pydantic).

Schemas validate and shape data at the HTTP edge only. They are deliberately
separate from domain models: models express internal invariants; schemas express
the wire contract. This keeps the API versionable without churning the domain.
"""
