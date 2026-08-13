"""Rule Engine (Part 6).

Evaluates a reusable business rule tree against a flat `facts` dict. Supports
AND / OR / NOT, arbitrary nesting, and comparison leaves with common operators.
Rules are plain data (JSON-friendly) so the future visual builder can produce and
store them, and so they can be versioned and audited.

Rule grammar (dicts):

    {"op": "and", "rules": [ <rule>, ... ]}
    {"op": "or",  "rules": [ <rule>, ... ]}
    {"op": "not", "rule":  <rule>}
    {"field": "lead_score", "cmp": "gte", "value": 80}
"""

from __future__ import annotations

from typing import Any

from backend.core.errors import ValidationError

_COMPARATORS = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gt": lambda a, b: a is not None and a > b,
    "gte": lambda a, b: a is not None and a >= b,
    "lt": lambda a, b: a is not None and a < b,
    "lte": lambda a, b: a is not None and a <= b,
    "in": lambda a, b: a in b,
    "contains": lambda a, b: bool(a) and b in a,
    "exists": lambda a, b: (a is not None) == bool(b),
}


class RuleEngine:
    def evaluate(self, rule: dict[str, Any] | None, facts: dict[str, Any]) -> bool:
        if not rule:
            return True  # no rule → always passes
        op = rule.get("op")
        if op == "and":
            return all(self.evaluate(r, facts) for r in rule.get("rules", []))
        if op == "or":
            return any(self.evaluate(r, facts) for r in rule.get("rules", []))
        if op == "not":
            return not self.evaluate(rule.get("rule"), facts)
        # Comparison leaf.
        if "field" in rule and "cmp" in rule:
            comparator = _COMPARATORS.get(rule["cmp"])
            if comparator is None:
                raise ValidationError(f"unknown rule comparator '{rule['cmp']}'")
            return bool(comparator(facts.get(rule["field"]), rule.get("value")))
        raise ValidationError("invalid rule node", details={"rule": rule})
