"""HTTP middleware — the request processing pipeline.

Ordered concerns applied to every request before it reaches a handler:
request-id assignment, timing, context establishment, and centralized error
translation. Middleware never contains business logic; it prepares the
`RequestContext` and enforces cross-cutting policy.
"""
