"""Task validators."""

from __future__ import annotations

from backend.core.errors import ValidationError
from backend.services.task_service.models import Task, TaskPriority

_VALID_PRIORITIES = {TaskPriority.LOW, TaskPriority.MEDIUM, TaskPriority.HIGH, TaskPriority.URGENT}
_VALID_RELATED = {"lead", "deal", "campaign", "client", "company", "contact", "agent_execution"}


def validate_task(task: Task) -> None:
    if not task.title.strip():
        raise ValidationError("task title is required")
    if task.priority not in _VALID_PRIORITIES:
        raise ValidationError(f"invalid priority '{task.priority}'")
    if task.related_type and task.related_type not in _VALID_RELATED:
        raise ValidationError(
            f"invalid related_type '{task.related_type}'", details={"allowed": sorted(_VALID_RELATED)}
        )
    if task.related_type and not task.related_id:
        raise ValidationError("related_id is required when related_type is set")
