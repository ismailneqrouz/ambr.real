"""Metrics registry (Prometheus-exportable).

Counters, gauges, and histograms with optional label sets. `export_prometheus`
renders the standard text exposition format so a `/metrics` endpoint can be
scraped directly. Histograms track count/sum plus fixed buckets, enough to derive
averages and rough percentiles for API/execution/queue latencies.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Optional

_DEFAULT_BUCKETS = (5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000)


def _key(name: str, labels: Optional[dict[str, str]]) -> str:
    if not labels:
        return name
    label_str = ",".join(f'{k}="{v}"' for k, v in sorted(labels.items()))
    return f"{name}{{{label_str}}}"


@dataclass
class Histogram:
    buckets: tuple[int, ...] = _DEFAULT_BUCKETS
    counts: list[int] = field(default_factory=lambda: [0] * (len(_DEFAULT_BUCKETS) + 1))
    total: int = 0
    sum: float = 0.0

    def observe(self, value: float) -> None:
        self.total += 1
        self.sum += value
        placed = False
        for i, b in enumerate(self.buckets):
            if value <= b:
                self.counts[i] += 1
                placed = True
                break
        if not placed:
            self.counts[-1] += 1

    @property
    def avg(self) -> float:
        return round(self.sum / self.total, 3) if self.total else 0.0


class MetricsRegistry:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._counters: dict[str, float] = {}
        self._gauges: dict[str, float] = {}
        self._histograms: dict[str, Histogram] = {}

    def increment(self, name: str, value: float = 1.0, *, labels: Optional[dict[str, str]] = None) -> None:
        with self._lock:
            k = _key(name, labels)
            self._counters[k] = self._counters.get(k, 0.0) + value

    def gauge(self, name: str, value: float, *, labels: Optional[dict[str, str]] = None) -> None:
        with self._lock:
            self._gauges[_key(name, labels)] = value

    def observe(self, name: str, value: float, *, labels: Optional[dict[str, str]] = None) -> None:
        with self._lock:
            k = _key(name, labels)
            self._histograms.setdefault(k, Histogram()).observe(value)

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            return {
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "histograms": {
                    k: {"count": h.total, "sum": round(h.sum, 3), "avg": h.avg}
                    for k, h in self._histograms.items()
                },
            }

    def export_prometheus(self) -> str:
        lines: list[str] = []
        with self._lock:
            for k, v in sorted(self._counters.items()):
                lines.append(f"{k} {v}")
            for k, v in sorted(self._gauges.items()):
                lines.append(f"{k} {v}")
            for k, h in sorted(self._histograms.items()):
                base = k.split("{", 1)[0]
                lines.append(f"{base}_count {h.total}")
                lines.append(f"{base}_sum {round(h.sum, 3)}")
        return "\n".join(lines) + "\n"


_metrics: Optional[MetricsRegistry] = None


def get_metrics() -> MetricsRegistry:
    global _metrics
    if _metrics is None:
        _metrics = MetricsRegistry()
    return _metrics
