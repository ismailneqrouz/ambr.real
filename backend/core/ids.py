"""Identifier generation.

Prefixed, sortable-ish identifiers make logs and databases far easier to reason
about than bare UUIDs: you can tell a tenant id from a lead id at a glance, and
the prefix guards against accidentally passing the wrong id to the wrong repo.
"""

from __future__ import annotations

import uuid


def new_id(prefix: str) -> str:
    """Generate a prefixed identifier, e.g. new_id('lead') -> 'lead_3f9c...'."""
    return f"{prefix}_{uuid.uuid4().hex}"


def new_request_id() -> str:
    return new_id("req")
