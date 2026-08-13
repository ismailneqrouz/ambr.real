"""Structured logging.

Every log line is enriched with the active request context (request_id,
tenant_id, workspace_id, actor_id) so that logs can be filtered per tenant and
correlated per request without manual plumbing. In production (`AMBR_LOG_JSON=1`)
lines are emitted as JSON for ingestion by a log pipeline; locally they are
human-readable.
"""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

from backend.core.config import get_settings
from backend.core.context import try_get_current_context


class ContextFilter(logging.Filter):
    """Injects request-context fields into every record."""

    def filter(self, record: logging.LogRecord) -> bool:
        ctx = try_get_current_context()
        fields = ctx.to_log_fields() if ctx else {}
        for key, value in fields.items():
            setattr(record, key, value)
        record.request_id = getattr(record, "request_id", None)
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", None),
            "tenant_id": getattr(record, "tenant_id", None),
            "workspace_id": getattr(record, "workspace_id", None),
            "actor_id": getattr(record, "actor_id", None),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


class HumanFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        rid = getattr(record, "request_id", None)
        tenant = getattr(record, "tenant_id", None)
        prefix = f"[{rid or '-'}]"
        if tenant:
            prefix += f"[tenant={tenant}]"
        base = f"{record.levelname:<7} {record.name}: {prefix} {record.getMessage()}"
        if record.exc_info:
            base += "\n" + self.formatException(record.exc_info)
        return base


_configured = False


def configure_logging() -> None:
    """Idempotently configure the root logger. Call once at process startup."""
    global _configured
    if _configured:
        return
    settings = get_settings()

    handler = logging.StreamHandler(sys.stdout)
    handler.addFilter(ContextFilter())
    handler.setFormatter(JsonFormatter() if settings.log_json else HumanFormatter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(settings.log_level.upper())
    _configured = True


def get_logger(name: str) -> logging.Logger:
    configure_logging()
    return logging.getLogger(name)
