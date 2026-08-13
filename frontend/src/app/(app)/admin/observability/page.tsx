"use client";

import { useEffect, useState } from "react";
import { adminApi } from "@/lib/api/admin-services";
import { Card } from "@/components/ui";

// Observability (metrics + traces). Prometheus text is exported at /metrics.
export default function ObservabilityPage() {
  const [metrics, setMetrics] = useState<Awaited<ReturnType<typeof adminApi.metrics>> | null>(null);

  useEffect(() => {
    void adminApi.metrics().then(setMetrics);
  }, []);

  return (
    <div className="space-y-6">
      <Card title="Counters" action={<span className="text-xs text-slate-500">exported to Prometheus at /metrics</span>}>
        <div className="space-y-1.5">
          {metrics && Object.entries(metrics.counters).map(([k, v]) => (
            <div key={k} className="flex items-center justify-between font-mono text-xs">
              <span className="text-slate-400">{k}</span>
              <span className="text-slate-200">{v}</span>
            </div>
          ))}
          {metrics && Object.keys(metrics.counters).length === 0 && <div className="text-sm text-slate-500">No counters yet.</div>}
        </div>
      </Card>

      <Card title="Latency histograms">
        <div className="space-y-2">
          {metrics && Object.entries(metrics.histograms).map(([k, h]) => (
            <div key={k} className="flex items-center justify-between text-sm">
              <span className="font-mono text-xs text-slate-400">{k}</span>
              <span className="text-slate-300">{h.avg} ms avg · {h.count} obs</span>
            </div>
          ))}
        </div>
      </Card>

      <div className="rounded-xl border border-surface-border bg-surface-soft p-4 text-xs text-slate-500">
        Every request is wrapped in a trace span whose id is the correlation id (returned as <code className="text-slate-300">X-Trace-ID</code>). Downstream execution and tool spans nest under it — OpenTelemetry-shaped, swap the collector for an OTLP exporter in production.
      </div>
    </div>
  );
}
