"""Automation Templates (Part 20).

Reusable starting points a tenant can instantiate. Templates are pure data — a
name, a trigger, an optional condition, and steps — turned into a real Automation
by the registry. They are illustrative blueprints, not running automations.
"""

from __future__ import annotations

from typing import Any

AUTOMATION_TEMPLATES: dict[str, dict[str, Any]] = {
    "new_lead_pipeline": {
        "name": "New Lead Pipeline",
        "description": "Enrich, profile, and route every newly created lead.",
        "trigger": {"kind": "event", "event_type": "lead.created"},
        "condition": None,
        "steps": [
            {"execution_type": "ai.agent", "inputs": {"agent_name": "Company Research Agent", "expected_output": {"summary": "string"}}},
            {"execution_type": "ai.agent", "inputs": {"agent_name": "Psychology Profile Agent", "expected_output": {"summary": "string"}}},
            {"execution_type": "notification.send", "inputs": {"title": "New lead enriched", "body": "A new lead was enriched and profiled.", "notification_type": "import.completed"}},
        ],
    },
    "inbound_lead": {
        "name": "Inbound Lead",
        "description": "Fast-track high-intent inbound leads to outreach.",
        "trigger": {"kind": "event", "event_type": "lead.created"},
        "condition": {"field": "lead_score", "cmp": "gte", "value": 0.8},
        "steps": [
            {"execution_type": "ai.agent", "inputs": {"agent_name": "Email Generator", "expected_output": {"summary": "string"}}, "requires_approval": True},
            {"execution_type": "notification.send", "inputs": {"title": "Outreach ready", "body": "Approve the generated outreach email.", "notification_type": "approval.needed"}},
        ],
    },
    "meeting_follow_up": {
        "name": "Meeting Follow-up",
        "description": "Summarize a finished meeting and notify the owner.",
        "trigger": {"kind": "event", "event_type": "meeting.completed"},
        "condition": None,
        "steps": [
            {"execution_type": "ai.agent", "inputs": {"agent_name": "Meeting Preparation Agent", "expected_output": {"summary": "string"}}},
            {"execution_type": "notification.send", "inputs": {"title": "Meeting summary ready", "body": "The meeting summary is available.", "notification_type": "ai.finished"}},
        ],
    },
    "deal_won_onboarding": {
        "name": "Customer Onboarding",
        "description": "Kick off onboarding when a deal is won.",
        "trigger": {"kind": "event", "event_type": "deal.won"},
        "condition": None,
        "steps": [
            {"execution_type": "notification.send", "inputs": {"title": "Deal won — start onboarding", "body": "A deal closed. Onboarding kicked off.", "notification_type": "campaign.completed"}},
        ],
    },
    "re_engagement_campaign": {
        "name": "Re-engagement Campaign",
        "description": "Re-engage cold leads on a schedule.",
        "trigger": {"kind": "scheduled", "interval_seconds": 86400},
        "condition": None,
        "steps": [
            {"execution_type": "ai.agent", "inputs": {"agent_name": "Follow-up Composer", "expected_output": {"summary": "string"}}},
        ],
    },
}


def list_templates() -> list[dict[str, Any]]:
    return [{"key": k, **v} for k, v in AUTOMATION_TEMPLATES.items()]
