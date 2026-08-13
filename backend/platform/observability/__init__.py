"""Observability (Parts 3, 4, 5).

* `tracing`  — OpenTelemetry-shaped spans with correlation ids and parent/child
               timing. The exporter is pluggable (a no-op collector today; wire an
               OTLP exporter later without touching call sites).
* `metrics`  — a counter/gauge/histogram registry, tenant-taggable, exportable in
               Prometheus text format.

Both are process-global singletons accessed through the SDK / middleware so every
request, execution, and external call can be traced and measured consistently.
"""

from backend.platform.observability.metrics import Histogram, MetricsRegistry, get_metrics
from backend.platform.observability.tracing import Span, Tracer, get_tracer

__all__ = ["Tracer", "Span", "get_tracer", "MetricsRegistry", "Histogram", "get_metrics"]
