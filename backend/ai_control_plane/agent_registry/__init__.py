"""Agent Registry (Part 2).

AMBR never hardcodes agents. Every external CrewAI agent *registers itself* as
metadata — capabilities, required context, allowed tools, limits, health. The
control plane reads this metadata to validate and route executions. The registry
stores descriptions of agents, never their implementation (that lives in CrewAI).
"""

from backend.ai_control_plane.agent_registry.models import AgentDefinition, AgentHealth, AgentStatus
from backend.ai_control_plane.agent_registry.repository import InMemoryAgentRepository
from backend.ai_control_plane.agent_registry.service import AgentRegistry

__all__ = [
    "AgentDefinition",
    "AgentHealth",
    "AgentStatus",
    "InMemoryAgentRepository",
    "AgentRegistry",
]
