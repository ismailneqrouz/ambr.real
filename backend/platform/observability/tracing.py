"""Distributed tracing (OpenTelemetry-ready).

A `Span` is a timed unit of work with a trace id, span id, optional parent, and
attributes. `Tracer.start_span` returns a context manager; nested `with` blocks
form a parent/child tree sharing one trace id (the request's correlation id). The
completed spans are handed to a pluggable collector — an in-memory ring buffer by
default (queryable for the execution/API/worker timelines), swappable for an OTLP
exporter in production by replacing the collector.

This deliberately mirrors the OpenTelemetry span model so migrating to the real
SDK is a drop-in: same span shape, same start/end semantics.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Iterator, Optional

from backend.core.ids import new_id


@dataclass
class Span:
    trace_id: str
    span_id: str
    name: str
    parent_id: Optional[str] = None
    start_ns: int = field(default_factory=time.perf_counter_ns)
    end_ns: Optional[int] = None
    attributes: dict[str, Any] = field(default_factory=dict)
    status: str = "ok"  # ok | error

    @property
    def duration_ms(self) -> float:
        if self.end_ns is None:
            return 0.0
        return round((self.end_ns - self.start_ns) / 1_000_000, 3)

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id, "span_id": self.span_id, "name": self.name,
            "parent_id": self.parent_id, "duration_ms": self.duration_ms,
            "status": self.status, "attributes": self.attributes,
        }


class _RingCollector:
    """Bounded in-memory span buffer. The OTLP exporter replaces this."""

    def __init__(self, capacity: int = 5000) -> None:
        self._lock = threading.RLock()
        self._spans: deque[Span] = deque(maxlen=capacity)

    def collect(self, span: Span) -> None:
        with self._lock:
            self._spans.append(span)

    def recent(self, *, trace_id: Optional[str] = None, limit: int = 200) -> list[Span]:
        with self._lock:
            spans = [s for s in self._spans if trace_id is None or s.trace_id == trace_id]
        return spans[-limit:]


class Tracer:
    def __init__(self) -> None:
        self._collector = _RingCollector()
        self._local = threading.local()

    def _stack(self) -> list[Span]:
        if not hasattr(self._local, "stack"):
            self._local.stack = []
        return self._local.stack

    @contextmanager
    def start_span(
        self, name: str, *, trace_id: Optional[str] = None, attributes: Optional[dict[str, Any]] = None
    ) -> Iterator[Span]:
        stack = self._stack()
        parent = stack[-1] if stack else None
        span = Span(
            trace_id=trace_id or (parent.trace_id if parent else new_id("trace")),
            span_id=new_id("span"), name=name, parent_id=parent.span_id if parent else None,
            attributes=attributes or {},
        )
        stack.append(span)
        try:
            yield span
        except Exception:
            span.status = "error"
            raise
        finally:
            span.end_ns = time.perf_counter_ns()
            stack.pop()
            self._collector.collect(span)

    def recent(self, *, trace_id: Optional[str] = None, limit: int = 200) -> list[Span]:
        return self._collector.recent(trace_id=trace_id, limit=limit)


_tracer: Optional[Tracer] = None


def get_tracer() -> Tracer:
    global _tracer
    if _tracer is None:
        _tracer = Tracer()
    return _tracer
