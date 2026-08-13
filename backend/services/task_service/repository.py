"""Task repository."""

from __future__ import annotations

from backend.domain.base_repository import DomainRepository
from backend.services.task_service.models import Task


class InMemoryTaskRepository(DomainRepository[Task]):
    collection_name = "tasks"
