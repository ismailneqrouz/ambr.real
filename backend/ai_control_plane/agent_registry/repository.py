"""Agent registry repository — tenant-scoped, not workspace-scoped."""

from __future__ import annotations

from typing import Optional

from backend.ai_control_plane.agent_registry.models import AgentDefinition
from backend.core.context import RequestContext
from backend.repositories.base import TenantScopedRepository


class InMemoryAgentRepository(TenantScopedRepository[AgentDefinition]):
    collection_name = "ai_agents"
    workspace_scoped = False

    def find_by_name(self, ctx: RequestContext, name: str) -> Optional[AgentDefinition]:
        for agent in self.list(ctx):
            if agent.name == name:
                return agent
        return None
