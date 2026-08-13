"""Rate-limiting hook (in-memory token buckets).

A per-actor/per-IP fixed-window limiter for the foundation phase. It demonstrates
the gateway hook; production swaps the in-memory counters for the Redis adapter
(atomic INCR with expiry) without changing the middleware contract.
"""

from __future__ import annotations

import threading
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from backend.core.config import get_settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app) -> None:
        super().__init__(app)
        self._lock = threading.Lock()
        self._window_start = int(time.time() // 60)
        self._counts: dict[str, int] = {}
        self._limit = get_settings().rate_limit_per_minute

    def _key(self, request: Request) -> str:
        auth = request.headers.get("Authorization", "")
        if auth:
            return f"tok:{auth[-16:]}"
        return f"ip:{request.client.host if request.client else 'unknown'}"

    async def dispatch(self, request: Request, call_next) -> Response:
        now_window = int(time.time() // 60)
        key = self._key(request)
        with self._lock:
            if now_window != self._window_start:
                self._window_start = now_window
                self._counts.clear()
            count = self._counts.get(key, 0) + 1
            self._counts[key] = count
        if count > self._limit:
            return JSONResponse(
                status_code=429,
                content={"error": {"code": "rate_limited", "message": "rate limit exceeded", "details": {}}},
            )
        return await call_next(request)
