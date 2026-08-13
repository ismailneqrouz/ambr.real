"""Client domain events."""

from __future__ import annotations


class ClientEvents:
    CREATED = "client.created"
    UPDATED = "client.updated"
    STATUS_CHANGED = "client.status_changed"
    DELETED = "client.deleted"
