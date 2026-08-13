"""Priority Engine (Part 8).

Computes an integer priority score for an execution (lower = runs first) from the
base priority band plus business signals: lead score, deal value, customer tier,
deadline urgency, and an explicit manual override. Kept pure so priority policy is
testable in isolation; the manager stamps the score onto the execution.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from backend.execution_os.models import PRIORITY_RANK, BusinessExecution, ExecutionPriority


class PriorityEngine:
    def score(
        self,
        execution: BusinessExecution,
        *,
        signals: Optional[dict[str, Any]] = None,
        manual_override: Optional[ExecutionPriority] = None,
    ) -> int:
        signals = signals or {}
        band = manual_override or execution.priority
        # Base: 1000 per band so signals only reorder within/near a band.
        score = PRIORITY_RANK[band] * 1000

        # Business signals subtract from the score (raise priority).
        lead_score = float(signals.get("lead_score", 0.0))
        deal_value = float(signals.get("deal_value", 0.0))
        tier = signals.get("customer_tier", "standard")

        score -= int(lead_score * 300)                    # hot leads jump ahead
        score -= min(int(deal_value / 1000), 300)         # bigger deals first
        score -= {"enterprise": 200, "growth": 100}.get(tier, 0)

        # Deadline urgency.
        if execution.scheduled_for:
            seconds_left = (execution.scheduled_for - datetime.now(timezone.utc)).total_seconds()
            if seconds_left < 3600:
                score -= 250
            elif seconds_left < 86400:
                score -= 100

        return score
