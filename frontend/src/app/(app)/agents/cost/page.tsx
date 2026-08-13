"use client";

import { useEffect, useState } from "react";
import { aiCostApi } from "@/lib/api/ai-services";
import type { CostSummary } from "@/lib/api/ai-types";
import { Card, Stat } from "@/components/ui";

export default function CostDashboard() {
  const [cost, setCost] = useState<CostSummary | null>(null);

  useEffect(() => {
    void aiCostApi.summary().then(setCost);
  }, []);

  if (!cost) return <div className="text-slate-400">Loading cost dashboard…</div>;

  const usedPct = Math.min(100, (cost.daily_usd / cost.daily_budget_usd) * 100);
  const maxAgent = Math.max(1, ...Object.values(cost.by_agent));

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-4">
        <Stat label="Today" value={`$${cost.daily_usd.toFixed(2)}`} hint={`of $${cost.daily_budget_usd.toFixed(0)} budget`} />
        <Stat label="This month" value={`$${cost.monthly_usd.toFixed(2)}`} />
        <Stat label="Forecast (mo.)" value={`$${cost.forecast_month_usd.toFixed(2)}`} />
        <Stat label="Remaining today" value={`$${cost.remaining_daily_usd.toFixed(2)}`} />
      </div>

      <Card title="Daily budget usage">
        <div className="h-4 w-full overflow-hidden rounded bg-surface">
          <div className={`h-full ${usedPct > 90 ? "bg-red-500" : "bg-brand-600"}`} style={{ width: `${usedPct}%` }} />
        </div>
        <div className="mt-2 text-xs text-slate-500">{usedPct.toFixed(1)}% of daily budget used</div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Cost by agent">
          <div className="space-y-2">
            {Object.entries(cost.by_agent).map(([agent, v]) => (
              <div key={agent} className="flex items-center gap-3">
                <span className="w-48 truncate text-xs text-slate-400">{agent}</span>
                <div className="h-3 flex-1 overflow-hidden rounded bg-surface">
                  <div className="h-full bg-emerald-500" style={{ width: `${(v / maxAgent) * 100}%` }} />
                </div>
                <span className="w-16 text-right text-xs text-slate-300">${v.toFixed(1)}</span>
              </div>
            ))}
          </div>
        </Card>
        <Card title="Cost by dimension">
          <div className="space-y-2">
            {Object.entries(cost.by_dimension).map(([dim, v]) => (
              <div key={dim} className="flex items-center justify-between text-sm">
                <span className="text-slate-400">{dim}</span>
                <span className="text-slate-200">${v.toFixed(2)}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
