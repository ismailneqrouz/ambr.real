"use client";

import { useEffect, useState } from "react";
import { opsMetricsApi } from "@/lib/api/operations-services";
import type { OpsMetrics } from "@/lib/api/operations-types";
import { Card, Stat } from "@/components/ui";

// Execution metrics (Part 18).
export default function MetricsPage() {
  const [m, setM] = useState<OpsMetrics | null>(null);

  useEffect(() => {
    void opsMetricsApi.overview().then(setM);
  }, []);

  if (!m) return <div className="text-slate-400">Loading metrics…</div>;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-4">
        <Stat label="Total executions" value={String(m.total)} hint={`${m.completed} completed`} />
        <Stat label="Success rate" value={`${Math.round(m.success_rate * 100)}%`} hint={`${Math.round(m.failure_rate * 100)}% failed`} />
        <Stat label="Avg execution" value={`${m.avg_execution_ms} ms`} hint={`${m.avg_retries} avg retries`} />
        <Stat label="Cost / execution" value={`$${m.avg_cost_usd.toFixed(3)}`} hint={`$${m.total_cost_usd.toFixed(2)} total`} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Distribution title="By status" data={m.by_status} tone="bg-brand-600" />
        <Distribution title="By queue" data={m.by_queue} tone="bg-sky-500" />
        <Distribution title="By type" data={m.by_type} tone="bg-emerald-500" />
      </div>
    </div>
  );
}

function Distribution({ title, data, tone }: { title: string; data: Record<string, number>; tone: string }) {
  const entries = Object.entries(data).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...entries.map(([, v]) => v));
  return (
    <Card title={title}>
      <div className="space-y-2">
        {entries.map(([k, v]) => (
          <div key={k} className="flex items-center gap-3">
            <span className="w-32 truncate text-xs text-slate-400">{k}</span>
            <div className="h-3 flex-1 overflow-hidden rounded bg-surface">
              <div className={`h-full ${tone}`} style={{ width: `${(v / max) * 100}%` }} />
            </div>
            <span className="w-6 text-right text-xs text-slate-300">{v}</span>
          </div>
        ))}
      </div>
    </Card>
  );
}
