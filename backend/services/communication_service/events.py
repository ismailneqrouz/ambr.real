"""Communication domain events."""

from __future__ import annotations


class CommunicationEvents:
    CREATED = "communication.created"
    UPDATED = "communication.updated"
    MESSAGE_SENT = "communication.message_sent"
    MESSAGE_RECEIVED = "communication.message_received"
    CALL_COMPLETED = "communication.call_completed"
    STATE_CHANGED = "communication.state_changed"
    DELETED = "communication.deleted"
