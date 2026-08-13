"""Canonical event-type catalog.

Event types are namespaced `domain.past_tense`. Keeping them in one enum makes
the event vocabulary discoverable and prevents typo-drift between producers and
consumers. Adding a new event is a one-line addition here.
"""

from __future__ import annotations

from enum import Enum


class EventType(str, Enum):
    # Identity / tenancy
    TENANT_CREATED = "tenant.created"
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    ORGANIZATION_CREATED = "organization.created"
    WORKSPACE_CREATED = "workspace.created"

    # Access control
    ROLE_CREATED = "role.created"
    PERMISSION_CHANGED = "permission.changed"

    # Sessions
    SESSION_STARTED = "session.started"
    SESSION_CLOSED = "session.closed"

    # Configuration / features
    SETTINGS_CHANGED = "settings.changed"
    FEATURE_FLAG_CHANGED = "feature_flag.changed"

    # Sales domain (future services emit these; defined now for stability)
    LEAD_CREATED = "lead.created"
    LEAD_UPDATED = "lead.updated"
    CAMPAIGN_STARTED = "campaign.started"

    # External AI control plane
    AGENT_EXECUTION_STARTED = "agent_execution.started"
    AGENT_EXECUTION_COMPLETED = "agent_execution.completed"

    # Memory foundation
    MEMORY_UPDATED = "memory.updated"
