"""Task domain events."""

from __future__ import annotations


class TaskEvents:
    CREATED = "task.created"
    UPDATED = "task.updated"
    COMPLETED = "task.completed"
    STATE_CHANGED = "task.state_changed"
    DELETED = "task.deleted"
