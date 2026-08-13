"""Request-context middleware.

Assigns each request a `request_id` and timestamp, seeds an anonymous
`RequestContext`, binds it to the ambient context var (for logging), and returns
the `X-Request-ID` header. Authentication middleware later upgrades the anonymous
context into an authenticated one; this middleware guarantees a context always
exists.
"""

from __future__ import annotations

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from backend.core.context import (
    RequestContext,
    reset_current_context,
    set_current_context,
)
from backend.core.ids import new_request_id
from backend.core.logging import get_logger

logger = get_logger("ambr.gateway")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or new_request_id()
        ctx = RequestContext.anonymous(request_id)
        ctx.metadata["method"] = request.method
        ctx.metadata["path"] = request.url.path
        ctx.metadata["client"] = request.client.host if request.client else None

        # Make the base context available to handlers and logs.
        request.state.context = ctx
        token = set_current_context(ctx)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            reset_current_context(token)

        elapsed_ms = (time.perf_counter() - started) * 1000
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "%s %s -> %s (%.1fms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response
