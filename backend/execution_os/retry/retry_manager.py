"""Retry Manager.

Decides whether a failed execution should retry and how long to back off. Pure
policy (exponential backoff with a cap), so retry behaviour is testable in
isolation. The Execution Manager applies the decision.
"""

from __future__ import annotations

from backend.execution_os.models import BusinessExecution


class RetryManager:
    def __init__(self, *, base_delay_seconds: int = 2, max_delay_seconds: int = 300) -> None:
        self._base = base_delay_seconds
        self._max = max_delay_seconds

    def should_retry(self, execution: BusinessExecution) -> bool:
        return execution.retry_count < execution.max_retries

    def next_delay_seconds(self, execution: BusinessExecution) -> int:
        # Exponential backoff: base * 2^retry_count, capped.
        return min(self._base * (2 ** execution.retry_count), self._max)
