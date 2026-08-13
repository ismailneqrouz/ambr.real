"""CrewAI Connector (Part 6).

Integration boundary to CrewAI — AMBR's intelligence layer. CrewAI never queries
AMBR; it receives exactly one `AIExecutionPackage` and returns a result plus
usage/metrics/logs. AMBR does not reason — this connector does not either. In the
foundation phase it simulates a CrewAI run: it echoes the package's expected
output shape and reports plausible token usage, WITHOUT any reasoning.

The real transport (HTTP to the CrewAI gateway) attaches behind `run` keyed on
`AGENT_CREWAI_URL`; the contract is unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from backend.ai_control_plane.execution.package import AIExecutionPackage


@dataclass
class CrewAIResult:
    execution_id: str
    ok: bool
    output: dict[str, Any] = field(default_factory=dict)
    tokens: dict[str, int] = field(default_factory=dict)     # prompt/completion/total/api_calls
    metrics: dict[str, Any] = field(default_factory=dict)    # agent_ms, tool_ms, ...
    logs: list[str] = field(default_factory=list)
    error: str | None = None


class CrewAIConnector:
    def run(self, package: AIExecutionPackage) -> CrewAIResult:
        """Simulate a CrewAI execution from a package. No reasoning performed."""
        if not package.metadata.tenant_id or not package.metadata.workspace_id:
            return CrewAIResult(execution_id=package.metadata.execution_id, ok=False, error="unscoped package")

        # Produce output shaped like the requested expected_output. Values are
        # placeholders — the real intelligence comes from CrewAI, not AMBR.
        output: dict[str, Any] = {}
        for key, spec in (package.expected_output or {}).items():
            output[key] = _placeholder_for(spec)

        n_ctx_keys = len(package.context)
        prompt_tokens = 400 + n_ctx_keys * 25
        completion_tokens = 220
        return CrewAIResult(
            execution_id=package.metadata.execution_id,
            ok=True,
            output=output or {"summary": "simulated result", "confidence": 0.82},
            tokens={
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
                "api_calls": 1,
            },
            metrics={"agent_ms": 850, "tool_ms": 120},
            logs=[f"received package for agent={package.metadata.agent_name}"],
        )


def _placeholder_for(spec: Any) -> Any:
    if spec == "number" or spec == "float":
        return 0.0
    if spec == "list":
        return []
    if spec == "object":
        return {}
    return ""
