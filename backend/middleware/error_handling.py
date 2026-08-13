"""Centralized error translation.

Domain errors (`AmbrError` subclasses) are mapped to HTTP responses in exactly
one place. Services never raise HTTP exceptions; this handler is the sole
translation boundary, so the same services work unchanged behind a worker or a
gRPC transport. Tenant-isolation errors are logged at high severity.
"""

from __future__ import annotations

from datetime import datetime, timezone

from starlette.requests import Request
from starlette.responses import JSONResponse

from backend.core.config import get_settings
from backend.core.errors import AmbrError, TenantIsolationError
from backend.core.logging import get_logger

logger = get_logger("ambr.errors")


def _meta(request: Request) -> dict:
    ctx = getattr(request.state, "context", None)
    return {
        "request_id": getattr(ctx, "request_id", None),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "api_version": get_settings().api_version,
    }


async def ambr_error_handler(request: Request, exc: AmbrError) -> JSONResponse:
    if isinstance(exc, TenantIsolationError):
        logger.error("TENANT ISOLATION VIOLATION: %s | details=%s", exc.message, exc.details)
    else:
        logger.warning("%s: %s", exc.code, exc.message)
    body = exc.to_dict()
    body["meta"] = _meta(request)
    return JSONResponse(status_code=exc.http_status, content=body)


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled error: %s", exc)
    body = {
        "error": {"code": "internal_error", "message": "an unexpected error occurred", "details": {}},
        "meta": _meta(request),
    }
    return JSONResponse(status_code=500, content=body)
