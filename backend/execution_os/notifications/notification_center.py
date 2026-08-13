"""Notification Center (Part 13).

Unified, multi-channel notifications (in-app, email, Slack, Teams, webhook, push,
SMS; WhatsApp reserved). Foundation phase: channel delivery is simulated (each
requested channel is recorded as "sent"), with a single `notify`/`send` entry
point that real channel adapters attach behind later. Notifications are tenant +
user scoped; reads require `can_view_notifications`.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.execution_os.events import ExecutionOSEvents
from backend.security.permissions import Permission
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class Channel(str, Enum):
    IN_APP = "in_app"
    EMAIL = "email"
    SLACK = "slack"
    TEAMS = "teams"
    WEBHOOK = "webhook"
    PUSH = "push"
    SMS = "sms"
    WHATSAPP = "whatsapp"  # reserved


@dataclass
class Notification:
    id: str
    tenant_id: str
    workspace_id: Optional[str]
    user_id: str
    title: str
    body: str
    notification_type: str = "generic"     # execution.started | approval.needed | ...
    level: str = "info"                     # info | success | warning | error
    channels: list[str] = field(default_factory=lambda: [Channel.IN_APP.value])
    delivered: list[str] = field(default_factory=list)
    read: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "user_id": self.user_id, "title": self.title, "body": self.body,
            "notification_type": self.notification_type, "level": self.level,
            "channels": self.channels, "delivered": self.delivered, "read": self.read,
            "created_at": self.created_at.isoformat(), "data": self.data,
        }


class NotificationCenter:
    def __init__(self, *, permissions: PermissionService, events: EventService) -> None:
        self._permissions = permissions
        self._events = events
        self._lock = threading.RLock()
        self._by_user: dict[tuple[str, str], list[Notification]] = {}

    def send(
        self,
        ctx: RequestContext,
        *,
        user_id: str,
        title: str,
        body: str,
        notification_type: str = "generic",
        level: str = "info",
        channels: Optional[list[str]] = None,
        data: Optional[dict[str, Any]] = None,
    ) -> Notification:
        tenant = ctx.require_tenant()
        channels = channels or [Channel.IN_APP.value]
        notification = Notification(
            id=new_id("notif"), tenant_id=tenant, workspace_id=ctx.workspace_id,
            user_id=user_id, title=title, body=body, notification_type=notification_type,
            level=level, channels=channels, delivered=list(channels), data=data or {},
        )
        with self._lock:
            self._by_user.setdefault((tenant, user_id), []).append(notification)
        self._events.publish(
            ctx, ExecutionOSEvents.NOTIFICATION_SENT,
            {"notification_id": notification.id, "type": notification_type, "user_id": user_id},
        )
        return notification

    def list_for_actor(self, ctx: RequestContext, *, unread_only: bool = False) -> list[Notification]:
        self._permissions.require(ctx, Permission.VIEW_NOTIFICATIONS.value)
        tenant, actor = ctx.require_tenant(), ctx.require_actor()
        with self._lock:
            items = list(self._by_user.get((tenant, actor.id), []))
        if unread_only:
            items = [n for n in items if not n.read]
        return sorted(items, key=lambda n: n.created_at, reverse=True)

    def mark_read(self, ctx: RequestContext, notification_id: str) -> None:
        tenant, actor = ctx.require_tenant(), ctx.require_actor()
        with self._lock:
            for n in self._by_user.get((tenant, actor.id), []):
                if n.id == notification_id:
                    n.read = True
