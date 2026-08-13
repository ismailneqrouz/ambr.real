"""Context Firewall — the boundary that sanitizes context before it leaves AMBR.

Part of the Phase 3 context boundary, built here because it is integral to the AI
Control Plane: no context reaches an external agent without passing through it.
The firewall enforces what an agent is *allowed* to see — dropping keys the agent
did not declare it needs, redacting PII, and stamping the data-access scope —
before the context is placed into the AIExecutionPackage.
"""

from backend.ai_control_plane.context_firewall.firewall import ContextFirewall, FirewallDecision

__all__ = ["ContextFirewall", "FirewallDecision"]
