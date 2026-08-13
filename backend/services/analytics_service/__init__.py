"""Analytics service (Part - domain layer) — read-only aggregation.

Computes summaries over the domain data (lead funnel, pipeline, conversion,
activity). It is strictly read-only: it never mutates, emits, or transitions
anything. It reads through the workspace-scoped repositories so every aggregate
respects tenant + workspace isolation, and it is gated by `can_view_analytics`.
"""

from backend.services.analytics_service.service import AnalyticsService

__all__ = ["AnalyticsService"]
