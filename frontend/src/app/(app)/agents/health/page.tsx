"use client";

import { useEffect, useState } from "react";
import { aiHealthApi } from "@/lib/api/ai-services";
import type { HealthOverview } from "@/lib/api/ai-types";
import { Card } from "@/components/ui";
import { StateBadge } from "@/components/ai/AiNav";

export default function HealthDashboard() {
  const [health, setHealth] = useState<HealthOverview | null>(null);

  useEffect(() => {
    void aiHealthApi.overview().then(setHealth);
  }, []);

  if (!health) return <div className="text-slate-400">Loading health…</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <span className="text-sm text-slate-400">Overall platform health:</span>
        <StateBadge state={health.overall} />
      </div>
      <Card title="External dependencies">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {health.dependencies.map((d) => (
            <div key={d.name} className="rounded-xl border border-surface-border bg-surface p-4">
              <div className="flex items-center justify-between">
                <span className="font-medium text-white">{d.name}</span>
                <StateBadge state={d.state} />
              </div>
              <div className="mt-1 text-xs text-slate-500">{d.latency_ms} ms{d.detail ? ` · ${d.detail}` : ""}</div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
