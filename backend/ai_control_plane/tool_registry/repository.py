"""Tool registry repository."""

from __future__ import annotations

from typing import Optional

from backend.ai_control_plane.tool_registry.models import ToolDefinition
from backend.core.context import RequestContext
from backend.repositories.base import TenantScopedRepository


class InMemoryToolRepository(TenantScopedRepository[ToolDefinition]):
    collection_name = "ai_tools"
    workspace_scoped = False

    def find_by_name(self, ctx: RequestContext, name: str) -> Optional[ToolDefinition]:
        for tool in self.list(ctx):
            if tool.name == name:
                return tool
        return None
