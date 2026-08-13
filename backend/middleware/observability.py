"""Observability middleware (Parts 3, 4, 5).

Wraps every request in a root trace span (whose trace id is the request's
correlation id) and records API metrics: request count and latency histogram,
labeled by method and status class. This is the OpenTelemetry-shaped entry point —
downstream spans (execution, tool calls) nest under this root automatically.
"""

from __future__ import annotations

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from backend.platform.observability.metrics import get_metrics
from backend.platform.observability.tracing import get_tracer


class ObservabilityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        tracer = get_tracer()
        metrics = get_metrics()
        base = getattr(request.state, "context", None)
        trace_id = getattr(base, "request_id", None)

        started = time.perf_counter()
        with tracer.start_span(
            f"{request.method} {request.url.path}",
            trace_id=trace_id,
            attributes={"http.method": request.method, "http.path": request.url.path},
        ) as span:
            response = await call_next(request)
            span.attributes["http.status"] = response.status_code
            if response.status_code >= 500:
                span.status = "error"

        elapsed_ms = (time.perf_counter() - started) * 1000
        status_class = f"{response.status_code // 100}xx"
        metrics.increment("http_requests_total", labels={"method": request.method, "status": status_class})
        metrics.observe("http_request_duration_ms", elapsed_ms, labels={"method": request.method})
        response.headers["X-Trace-ID"] = trace_id or "-"
        return response
