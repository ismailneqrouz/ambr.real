"""Module registry (Part 2) — microservice-ready boundaries.

Every AMBR module declares a `ModuleManifest`: its name, responsibilities, the
modules it depends on, the events it publishes/consumes, and its API prefix. This
makes the modular-monolith boundaries *explicit and inspectable* — the dependency
graph is generated from it (deliverable #3), and each module is a candidate to
become an independent service without redesign (extract the module + its manifest
+ its API prefix + its events; the dependencies are already named).

Nothing here changes runtime behaviour; it is the architecture made data.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ModuleManifest:
    name: str
    boundary: str                     # future service boundary ("identity", "crm", ...)
    responsibilities: str
    depends_on: tuple[str, ...] = ()
    publishes: tuple[str, ...] = ()   # event prefixes
    consumes: tuple[str, ...] = ()
    api_prefix: str | None = None


# The canonical set of module boundaries. Ordered inner → outer.
MANIFESTS: list[ModuleManifest] = [
    ModuleManifest("core", "core", "Request context, config, logging, errors, ids."),
    ModuleManifest("events", "core", "Event bus + broker adapters.", publishes=("*",)),
    ModuleManifest("security", "identity", "Permission catalog, RBAC, password hashing, tokens."),
    ModuleManifest("identity", "identity", "Tenants, orgs, workspaces, users, roles, sessions.",
                   depends_on=("core", "security", "events"), publishes=("tenant.", "user.", "workspace.", "session."),
                   api_prefix="/api/v1"),
    ModuleManifest("configuration", "configuration", "Hierarchical runtime config + feature flags.",
                   depends_on=("core", "events"), api_prefix="/api/v1/config"),
    ModuleManifest("crm", "crm", "Companies, contacts, leads, deals, campaigns, communications, meetings, tasks, timeline.",
                   depends_on=("core", "identity", "events"), publishes=("lead.", "deal.", "company.", "campaign."),
                   api_prefix="/api/v1"),
    ModuleManifest("context", "context", "Context builder, firewall, graph, semantic memory & knowledge.",
                   depends_on=("core", "crm", "events"), consumes=("lead.", "deal."), api_prefix="/api/v1/context"),
    ModuleManifest("ai_control_plane", "ai", "Agent/tool registries, execution gateway, connectors, policy, cost, health.",
                   depends_on=("core", "context", "configuration", "events"),
                   publishes=("ai.",), api_prefix="/api/v1/ai"),
    ModuleManifest("execution_os", "execution", "Business execution manager, queues, automations, approvals, notifications.",
                   depends_on=("core", "ai_control_plane", "crm", "events"),
                   publishes=("execution.", "automation.", "approval.", "notification."),
                   consumes=("lead.", "deal.", "meeting."), api_prefix="/api/v1/operations"),
    ModuleManifest("sales_intelligence", "intelligence", "Signals, profiles, scores, buying committee, predictions, research.",
                   depends_on=("core", "crm", "context", "execution_os", "events"),
                   publishes=("intel.",), api_prefix="/api/v1/intelligence"),
    ModuleManifest("platform", "platform", "Observability, cache, secrets, billing, data protection, search, jobs, admin.",
                   depends_on=("core", "identity", "events"), api_prefix="/api/v1/admin"),
    ModuleManifest("notifications", "notifications", "Unified multi-channel notifications.",
                   depends_on=("core", "identity", "events"), publishes=("notification.",)),
    ModuleManifest("analytics", "analytics", "Cross-subsystem read-only analytics roll-ups.",
                   depends_on=("crm", "execution_os", "ai_control_plane")),
    ModuleManifest("integrations", "integrations", "External provider adapters (CrewAI, Temporal, comms, CRM).",
                   depends_on=("core", "platform")),
]


class ModuleRegistry:
    def __init__(self) -> None:
        self._manifests = {m.name: m for m in MANIFESTS}

    def list(self) -> list[ModuleManifest]:
        return list(self._manifests.values())

    def get(self, name: str) -> ModuleManifest | None:
        return self._manifests.get(name)

    def dependency_graph(self) -> dict[str, Any]:
        """Adjacency list (deliverable #3): module → the modules it depends on."""
        return {
            "nodes": [{"name": m.name, "boundary": m.boundary} for m in self._manifests.values()],
            "edges": [
                {"from": m.name, "to": dep}
                for m in self._manifests.values()
                for dep in m.depends_on
            ],
        }

    def boundaries(self) -> dict[str, list[str]]:
        """Group modules by their future service boundary."""
        grouped: dict[str, list[str]] = {}
        for m in self._manifests.values():
            grouped.setdefault(m.boundary, []).append(m.name)
        return grouped
