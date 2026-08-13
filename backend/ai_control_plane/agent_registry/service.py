"""Agent Registry service."""

from __future__ import annotations

from typing import Any, Optional

from backend.ai_control_plane.agent_registry.models import (
    AgentDefinition,
    AgentHealth,
    AgentStatus,
)
from backend.ai_control_plane.agent_registry.repository import InMemoryAgentRepository
from backend.ai_control_plane.events import ControlPlaneEvents
from backend.core.context import RequestContext
from backend.core.errors import ConflictError, NotFoundError
from backend.core.ids import new_id
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class AgentRegistry:
    def __init__(
        self,
        *,
        repository: InMemoryAgentRepository,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
    ) -> None:
        self._repo = repository
        self._permissions = permissions
        self._events = events
        self._audit = audit

    def register(self, ctx: RequestContext, *, name: str, **fields: Any) -> AgentDefinition:
        self._permissions.require(ctx, Permission.MANAGE_AGENTS.value)
        if self._repo.find_by_name(ctx, name):
            raise ConflictError(f"agent '{name}' is already registered")
        agent = AgentDefinition(id=new_id("agent"), name=name, owner=ctx.actor.id if ctx.actor else None, **fields)
        created = self._repo.create(agent, ctx)
        self._audit.record(
            ctx, action="ai.agent.registered", target_type="agent", target_id=created.id,
            new_value={"name": name, "version": created.version},
        )
        self._events.publish(ctx, ControlPlaneEvents.AGENT_REGISTERED, {"agent_id": created.id, "name": name})
        return created

    def get(self, ctx: RequestContext, agent_id: str) -> AgentDefinition:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        agent = self._repo.find_by_id(agent_id, ctx)
        if not agent:
            raise NotFoundError(f"agent {agent_id} not found")
        return agent

    def get_by_name(self, ctx: RequestContext, name: str) -> Optional[AgentDefinition]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        return self._repo.find_by_name(ctx, name)

    def list(self, ctx: RequestContext) -> list[AgentDefinition]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        return self._repo.list(ctx)

    def set_status(self, ctx: RequestContext, agent_id: str, status: AgentStatus) -> AgentDefinition:
        self._permissions.require(ctx, Permission.MANAGE_AGENTS.value)
        agent = self.get(ctx, agent_id)
        agent.status = status
        saved = self._repo.save(agent, ctx)
        self._events.publish(ctx, ControlPlaneEvents.AGENT_UPDATED, {"agent_id": agent_id})
        return saved

    def set_health(self, ctx: RequestContext, agent_id: str, health: AgentHealth) -> AgentDefinition:
        agent = self._repo.find_by_id(agent_id, ctx)
        if not agent:
            raise NotFoundError(f"agent {agent_id} not found")
        agent.health = health
        return self._repo.save(agent, ctx)

    def is_usable(self, agent: AgentDefinition, workspace_id: str) -> bool:
        """Whether an agent may run in the given workspace right now."""
        if agent.status != AgentStatus.ACTIVE:
            return False
        if agent.health == AgentHealth.OFFLINE:
            return False
        if agent.workspace_scope and workspace_id not in agent.workspace_scope:
            return False
        return True
