"""Notification service.

Delivers user-facing notifications (the frontend's notification area). In this
phase it stores notifications in-memory per (tenant, user) and exposes them for
retrieval; channel fan-out (email, in-app websocket, Slack) attaches to the same
`notify(...)` entry point later. Notifications are tenant + user scoped.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id


@dataclass
class Notification:
    id: str
    tenant_id: str
    user_id: str
    title: str
    body: str
    level: str = "info"  # info | success | warning | error
    read: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    data: dict[str, Any] = field(default_factory=dict)


class NotificationService:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._by_user: dict[tuple[str, str], list[Notification]] = {}

    def notify(
        self,
        ctx: RequestContext,
        *,
        user_id: str,
        title: str,
        body: str,
        level: str = "info",
        data: dict[str, Any] | None = None,
    ) -> Notification:
        tenant = ctx.require_tenant()
        notification = Notification(
            id=new_id("notif"),
            tenant_id=tenant,
            user_id=user_id,
            title=title,
            body=body,
            level=level,
            data=data or {},
        )
        with self._lock:
            self._by_user.setdefault((tenant, user_id), []).append(notification)
        return notification

    def list_for_actor(self, ctx: RequestContext, *, unread_only: bool = False) -> list[Notification]:
        tenant = ctx.require_tenant()
        actor = ctx.require_actor()
        with self._lock:
            items = list(self._by_user.get((tenant, actor.id), []))
        if unread_only:
            items = [n for n in items if not n.read]
        return sorted(items, key=lambda n: n.created_at, reverse=True)

    def mark_read(self, ctx: RequestContext, notification_id: str) -> None:
        tenant = ctx.require_tenant()
        actor = ctx.require_actor()
        with self._lock:
            for n in self._by_user.get((tenant, actor.id), []):
                if n.id == notification_id:
                    n.read = True
