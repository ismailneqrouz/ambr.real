"""FastAPI application factory — the API Gateway assembly.

Wires the middleware pipeline (request-id/context -> rate limit -> compression),
registers the centralized error handlers, mounts the versioned routers under
`/api/v1`, and attaches the built kernel to app state. This is the only place the
HTTP transport meets the kernel.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from starlette.middleware.gzip import GZipMiddleware

from backend.api.v1 import (
    audit as audit_router,
    auth as auth_router,
    config as config_router,
    execution as execution_router,
    features as features_router,
    health as health_router,
    identity as identity_router,
    me as me_router,
    sessions as sessions_router,
)
from backend.bootstrap import Kernel, build_kernel
from backend.core.config import get_settings
from backend.core.errors import AmbrError
from backend.core.logging import configure_logging
from backend.middleware.error_handling import ambr_error_handler, unhandled_error_handler
from backend.middleware.rate_limit import RateLimitMiddleware
from backend.middleware.request_context import RequestContextMiddleware
from backend.workers import register_workers


def create_app(kernel: Kernel | None = None) -> FastAPI:
    configure_logging()
    settings = get_settings()
    kernel = kernel or build_kernel(settings)
    register_workers(kernel.sdk)

    app = FastAPI(
        title="AMBR Backend Kernel",
        version=settings.api_version,
        description="AMBR — Autonomous Multi-Brain Revenue. Control-plane API gateway.",
    )
    app.state.kernel = kernel

    # --- middleware pipeline ---------------------------------------------------
    # Starlette runs the LAST-added middleware outermost. Add order below makes
    # execution: GZip -> RateLimit -> RequestContext -> Observability -> app, so
    # the trace span is opened after the request context (and its correlation id)
    # exists but around the actual handler work.
    from backend.middleware.observability import ObservabilityMiddleware

    app.add_middleware(ObservabilityMiddleware)
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(RateLimitMiddleware)
    if settings.enable_response_compression:
        app.add_middleware(GZipMiddleware, minimum_size=1024)

    # --- centralized error translation ----------------------------------------
    app.add_exception_handler(AmbrError, ambr_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)

    # --- routes: unversioned health + versioned API ---------------------------
    app.include_router(health_router.router)

    api = settings.api_version
    prefix = f"/api/{api}"
    app.include_router(auth_router.router, prefix=prefix)
    app.include_router(me_router.router, prefix=prefix)
    app.include_router(identity_router.router, prefix=prefix)
    app.include_router(config_router.router, prefix=prefix)
    app.include_router(features_router.router, prefix=prefix)
    app.include_router(sessions_router.router, prefix=prefix)
    app.include_router(execution_router.router, prefix=prefix)
    app.include_router(audit_router.router, prefix=prefix)

    # Phase 2: business data & domain operating system.
    from backend.api.v1.domains import domains_router

    app.include_router(domains_router, prefix=prefix)

    # Phase 3: context & memory engine.
    from backend.api.v1.context import context_router

    app.include_router(context_router, prefix=prefix)

    # Phase 4: AI control plane (REST + realtime WebSocket).
    from backend.api.v1.ai import ai_router

    app.include_router(ai_router, prefix=prefix)

    # Phase 5: execution operating system.
    from backend.api.v1.operations import operations_router

    app.include_router(operations_router, prefix=prefix)

    # Phase 6: sales intelligence platform.
    from backend.api.v1.intelligence import intelligence_router

    app.include_router(intelligence_router, prefix=prefix)

    # Phase 8: enterprise platform / admin center.
    from backend.api.v1.admin import admin_router

    app.include_router(admin_router, prefix=prefix)

    # Unauthenticated infrastructure probes (Kubernetes liveness + Prometheus).
    # In production these are network-restricted; they expose no tenant data.
    @app.get("/healthz", tags=["health"])
    def healthz() -> dict:
        return kernel.sdk.platform.health.liveness() if kernel.sdk.platform else {"status": "ok"}

    @app.get("/metrics", response_class=PlainTextResponse, tags=["health"])
    def metrics() -> str:
        return kernel.sdk.platform.observability.prometheus() if kernel.sdk.platform else ""

    return app


# Uvicorn entry point: `uvicorn backend.api.app:app`
app = create_app()
