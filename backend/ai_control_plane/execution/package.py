"""AI Execution Package (Part 7).

The one standardized object every CrewAI workflow receives. CrewAI never queries
AMBR — it is handed exactly this package and returns a result. The package bundles
everything an external agent needs and nothing it shouldn't see (context has
already passed the Context Firewall by the time it lands here).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExecutionMetadata:
    execution_id: str
    tenant_id: str
    workspace_id: str
    agent_id: str
    agent_name: str
    workflow_name: str
    requested_by: str
    request_id: str
    priority: int = 5


@dataclass
class Budget:
    max_cost_usd: float = 1.0
    max_tokens: int = 100_000
    remaining_daily_usd: float = 0.0


@dataclass
class ExecutionPolicies:
    allowed_models: list[str] = field(default_factory=list)
    data_access: str = "workspace"       # scope the agent may read
    pii_redacted: bool = True
    max_retries: int = 3
    timeout_seconds: int = 300


@dataclass
class AIExecutionPackage:
    metadata: ExecutionMetadata
    # Firewalled, ready-to-use context bundle (dict form).
    context: dict[str, Any]
    permissions: list[str]
    available_tools: list[dict[str, Any]]        # tool descriptors (no implementations)
    memory_references: list[str] = field(default_factory=list)
    knowledge_references: list[str] = field(default_factory=list)
    limits: dict[str, Any] = field(default_factory=dict)
    policies: ExecutionPolicies = field(default_factory=ExecutionPolicies)
    budget: Budget = field(default_factory=Budget)
    callbacks: dict[str, str] = field(default_factory=dict)   # e.g. {"on_progress": url}
    expected_output: dict[str, Any] = field(default_factory=dict)  # output schema
    workflow_metadata: dict[str, Any] = field(default_factory=dict)
    inputs: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "metadata": self.metadata.__dict__,
            "context": self.context,
            "permissions": self.permissions,
            "available_tools": self.available_tools,
            "memory_references": self.memory_references,
            "knowledge_references": self.knowledge_references,
            "limits": self.limits,
            "policies": self.policies.__dict__,
            "budget": self.budget.__dict__,
            "callbacks": self.callbacks,
            "expected_output": self.expected_output,
            "workflow_metadata": self.workflow_metadata,
            "inputs": self.inputs,
        }
