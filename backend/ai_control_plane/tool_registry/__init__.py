"""Tool Registry (Part 3).

Every external tool an agent can use registers here. CrewAI never learns tool
implementations — an agent requests a tool by id, the control plane validates and
brokers it. The registry stores tool metadata: provider, auth, scopes, rate
limits, health, latency.
"""

from backend.ai_control_plane.tool_registry.models import ToolDefinition, ToolHealth, ToolStatus
from backend.ai_control_plane.tool_registry.repository import InMemoryToolRepository
from backend.ai_control_plane.tool_registry.service import ToolRegistry

__all__ = [
    "ToolDefinition",
    "ToolHealth",
    "ToolStatus",
    "InMemoryToolRepository",
    "ToolRegistry",
]
