"""Task service (Part 11) — task management across all domains."""

from backend.services.task_service.models import Task
from backend.services.task_service.repository import InMemoryTaskRepository
from backend.services.task_service.service import TaskService

__all__ = ["Task", "InMemoryTaskRepository", "TaskService"]
