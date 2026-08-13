"""API gateway.

Nothing reaches a service except through this layer. The gateway owns routing,
versioning (`/api/v1`), validation (Pydantic schemas), the auth/authorization
dependencies, and the response envelope. Handlers are thin: they translate a
validated request into an SDK call under an authenticated context and shape the
result — no business logic lives here.
"""
