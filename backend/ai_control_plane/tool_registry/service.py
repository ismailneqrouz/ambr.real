"""Tool Registry service.

Also brokers tool execution: an agent never calls a tool directly — it asks the
control plane, which validates status/health/permission and (in this foundation)
returns a simulated invocation result. Real transports attach behind `execute`.
"""

from __future__ import annotations

from typing import Any

from backend.ai_control_plane.events import ControlPlaneEvents
from backend.ai_control_plane.tool_registry.models import ToolDefinition, ToolHealth, ToolStatus
from backend.ai_control_plane.tool_registry.repository import InMemoryToolRepository
from backend.core.context import RequestContext
from backend.core.errors import ConflictError, ExternalServiceError, NotFoundError
from backend.core.ids import new_id
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService


class ToolRegistry:
    def __init__(
        self,
        *,
        repository: InMemoryToolRepository,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
    ) -> None:
        self._repo = repository
        self._permissions = permissions
        self._events = events
        self._audit = audit

    def register(self, ctx: RequestContext, *, name: str, **fields: Any) -> ToolDefinition:
        self._permissions.require(ctx, Permission.MANAGE_TOOLS.value)
        if self._repo.find_by_name(ctx, name):
            raise ConflictError(f"tool '{name}' is already registered")
        tool = ToolDefinition(id=new_id("tool"), name=name, owner=ctx.actor.id if ctx.actor else None, **fields)
        created = self._repo.create(tool, ctx)
        self._audit.record(ctx, action="ai.tool.registered", target_type="tool", target_id=created.id, new_value={"name": name})
        self._events.publish(ctx, ControlPlaneEvents.TOOL_REGISTERED, {"tool_id": created.id, "name": name})
        return created

    def get(self, ctx: RequestContext, tool_id: str) -> ToolDefinition:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        tool = self._repo.find_by_id(tool_id, ctx)
        if not tool:
            raise NotFoundError(f"tool {tool_id} not found")
        return tool

    def list(self, ctx: RequestContext) -> list[ToolDefinition]:
        self._permissions.require(ctx, Permission.VIEW_EXECUTIONS.value)
        return self._repo.list(ctx)

    def is_usable(self, tool: ToolDefinition) -> bool:
        return tool.status == ToolStatus.ACTIVE and tool.health != ToolHealth.OFFLINE

    def execute(self, ctx: RequestContext, tool_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Broker a tool invocation. Simulated in the foundation phase.

        Real providers (Gmail, Twilio, Playwright, ...) attach behind this method
        keyed on `tool.provider`. The contract — validate then invoke — stays.
        """
        tool = self.get(ctx, tool_id)
        if not self.is_usable(tool):
            raise ExternalServiceError(f"tool '{tool.name}' is not usable (status={tool.status})")
        # Simulated invocation: echo a structured envelope, no real side effect.
        return {"tool": tool.name, "provider": tool.provider, "ok": True, "echo": payload}
