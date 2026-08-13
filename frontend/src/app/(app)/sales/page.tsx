"use client";

import { useEffect, useState } from "react";
import { analyticsApi } from "@/lib/api/domain-services";
import type { AnalyticsOverview } from "@/lib/api/domain-types";
import { Card, Stat } from "@/components/ui";

const fmt = (n: number) => `$${(n / 1000).toFixed(0)}k`;

export default function SalesDashboard() {
  const [data, setData] = useState<AnalyticsOverview | null>(null);

  useEffect(() => {
    void analyticsApi.overview().then(setData);
  }, []);

  if (!data) return <div className="text-slate-400">Loading dashboard…</div>;

  const funnel = Object.entries(data.leads.by_status);
  const stages = Object.entries(data.deals.by_stage);

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-4">
        <Stat label="Open pipeline" value={fmt(data.deals.pipeline_value)} hint={`${data.deals.open} open deals`} />
        <Stat label="Weighted pipeline" value={fmt(data.deals.weighted_pipeline_value)} />
        <Stat label="Leads" value={String(data.leads.total)} hint={`${data.leads.won} won`} />
        <Stat label="Meetings" value={String(data.activity.meetings)} hint={`${data.activity.communications} touches`} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Lead funnel">
          <div className="space-y-2">
            {funnel.map(([status, count]) => (
              <div key={status} className="flex items-center gap-3">
                <span className="w-28 text-xs text-slate-400">{status}</span>
                <div className="h-3 flex-1 overflow-hidden rounded bg-surface">
                  <div
                    className="h-full bg-brand-600"
                    style={{ width: `${(count / Math.max(1, data.leads.total)) * 100}%` }}
                  />
                </div>
                <span className="w-6 text-right text-xs text-slate-300">{count}</span>
              </div>
            ))}
          </div>
        </Card>

        <Card title="Deals by stage">
          <div className="space-y-2">
            {stages.map(([stage, count]) => (
              <div key={stage} className="flex items-center gap-3">
                <span className="w-32 text-xs text-slate-400">{stage}</span>
                <div className="h-3 flex-1 overflow-hidden rounded bg-surface">
                  <div
                    className="h-full bg-emerald-500"
                    style={{ width: `${(count / Math.max(1, data.deals.total)) * 100}%` }}
                  />
                </div>
                <span className="w-6 text-right text-xs text-slate-300">{count}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
