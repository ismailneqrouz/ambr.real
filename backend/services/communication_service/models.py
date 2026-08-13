"""Communication model + lifecycle states.

One record models any channel (email, call, WhatsApp, LinkedIn, message) in
either direction. The lifecycle tracks delivery/engagement for outbound and a
simple RECEIVED terminal for inbound.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from backend.domain.base_entity import DomainEntity


class CommunicationType:
    EMAIL = "email"
    CALL = "call"
    WHATSAPP = "whatsapp"
    LINKEDIN = "linkedin"
    MESSAGE = "message"


class CommunicationDirection:
    OUTBOUND = "outbound"
    INBOUND = "inbound"


class CommunicationStatus:
    PENDING = "PENDING"
    SENT = "SENT"
    DELIVERED = "DELIVERED"
    OPENED = "OPENED"
    REPLIED = "REPLIED"
    RECEIVED = "RECEIVED"
    FAILED = "FAILED"


@dataclass
class Communication(DomainEntity):
    type: str = CommunicationType.EMAIL
    direction: str = CommunicationDirection.OUTBOUND
    sender: str = ""       # user id / address / handle
    receiver: str = ""     # contact id / address / handle
    lead_id: Optional[str] = None
    company_id: Optional[str] = None
    contact_id: Optional[str] = None
    subject: str = ""
    content: str = ""
    # Duration in seconds for calls; None otherwise.
    duration_seconds: Optional[int] = None
