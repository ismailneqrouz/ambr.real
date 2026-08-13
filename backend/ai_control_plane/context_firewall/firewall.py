"""Context Firewall implementation.

Given a raw context bundle (from the Phase 1 ContextService) and an agent's
declared `required_context`, the firewall produces a minimized, sanitized bundle:

  1. Allow-list — keep only keys the agent declared it needs (least privilege).
  2. Redact    — mask obvious PII (emails, phone numbers) unless policy permits.
  3. Stamp     — annotate the data-access scope so the agent knows its bounds.

It is deliberately conservative: unknown keys are dropped, not passed. This is
the last line of defense before context crosses the AMBR boundary into CrewAI.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

_EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_PHONE_RE = re.compile(r"\+?\d[\d\s().-]{7,}\d")

# Context keys that are always safe to pass (framing, not sensitive payload).
_ALWAYS_ALLOWED = {"request_id", "tenant_id", "workspace_id", "enabled_features"}


@dataclass
class FirewallDecision:
    allowed_context: dict[str, Any]
    dropped_keys: list[str] = field(default_factory=list)
    redacted_keys: list[str] = field(default_factory=list)
    pii_redacted: bool = True


class ContextFirewall:
    def apply(
        self,
        *,
        raw_context: dict[str, Any],
        required_context: list[str],
        allow_pii: bool = False,
    ) -> FirewallDecision:
        allow = set(required_context) | _ALWAYS_ALLOWED
        allowed: dict[str, Any] = {}
        dropped: list[str] = []
        redacted: list[str] = []

        for key, value in raw_context.items():
            if key not in allow:
                dropped.append(key)
                continue
            if allow_pii:
                allowed[key] = value
            else:
                sanitized, changed = self._redact(value)
                allowed[key] = sanitized
                if changed:
                    redacted.append(key)

        return FirewallDecision(
            allowed_context=allowed,
            dropped_keys=sorted(dropped),
            redacted_keys=sorted(redacted),
            pii_redacted=not allow_pii,
        )

    # --- redaction ------------------------------------------------------------

    def _redact(self, value: Any) -> tuple[Any, bool]:
        if isinstance(value, str):
            new = _EMAIL_RE.sub("[redacted-email]", value)
            new = _PHONE_RE.sub("[redacted-phone]", new)
            return new, new != value
        if isinstance(value, dict):
            changed = False
            out: dict[str, Any] = {}
            for k, v in value.items():
                nv, c = self._redact(v)
                out[k] = nv
                changed = changed or c
            return out, changed
        if isinstance(value, list):
            changed = False
            out_list = []
            for item in value:
                nv, c = self._redact(item)
                out_list.append(nv)
                changed = changed or c
            return out_list, changed
        return value, False
