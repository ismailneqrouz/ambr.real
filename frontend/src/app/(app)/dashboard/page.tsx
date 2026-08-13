"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { analyticsApi } from "@/lib/api/domain-services";
import { aiCostApi, aiHealthApi } from "@/lib/api/ai-services";
import { opsMetricsApi } from "@/lib/api/operations-services";
import { signalsApi } from "@/lib/api/intelligence-services";
import type { AnalyticsOverview } from "@/lib/api/domain-types";
import type { CostSummary, HealthOverview } from "@/lib/api/ai-types";
import type { OpsMetrics } from "@/lib/api/operations-types";
import type { SignalDto } from "@/lib/api/intelligence-types";
import { Card, MetricCard, StatusBadge, Button } from "@/components/ui";
import { Can } from "@/components/Can";
import { useRealtime } from "@/providers/RealtimeProvider";
import { useAuth } from "@/lib/auth/context";
import { sdk } from "@/lib/sdk";

const fmt = (n: number) => `$${(n / 1000).toFixed(0)}k`;

// Enterprise dashboard (Part 6). A widget grid that adapts to permissions — each
// widget is wrapped in <Can>, so the board reflects the role. Live activity comes
// from the shared realtime connection.
export default function DashboardPage() {
  const { me } = useAuth();
  const { events, status } = useRealtime();
  const [sales, setSales] = useState<AnalyticsOverview | null>(null);
  const [ops, setOps] = useState<OpsMetrics | null>(null);
  const [cost, setCost] = useState<CostSummary | null>(null);
  const [health, setHealth] = useState<HealthOverview | null>(null);
  const [signals, setSignals] = useState<SignalDto[]>([]);

  useEffect(() => {
    void analyticsApi.overview().then(setSales).catch(() => {});
    void opsMetricsApi.overview().then(setOps).catch(() => {});
    void aiCostApi.summary().then(setCost).catch(() => {});
    void aiHealthApi.overview().then(setHealth).catch(() => {});
    void signalsApi.recent().then(setSignals).catch(() => {});
  }, []);

  const firstName = me?.user.name.split(" ")[0] ?? "there";

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold text-white">Welcome back, {firstName}</h1>
          <p className="text-sm text-slate-500">Your revenue operating system at a glance.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="ghost" size="sm" onClick={() => sdk.ui.command()}>⌘K Actions</Button>
          <Can permission="can_view_intelligence">
            <Link href="/intelligence"><Button size="sm">Open Intelligence</Button></Link>
          </Can>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Can permission="can_view_deals">
          <MetricCard label="Open pipeline" value={sales ? fmt(sales.deals.pipeline_value) : "—"} delta={sales ? `${sales.deals.open} open deals` : ""} />
        </Can>
        <Can permission="can_view_executions">
          <MetricCard label="Executions" value={ops ? String(ops.total) : "—"} delta={ops ? `${Math.round(ops.success_rate * 100)}% success` : ""} tone="success" />
        </Can>
        <Can permission="can_view_executions">
          <MetricCard label="AI spend today" value={cost ? `$${cost.daily_usd.toFixed(2)}` : "—"} delta={cost ? `of $${cost.daily_budget_usd.toFixed(0)} budget` : ""} />
        </Can>
        <Can permission="can_view_intelligence">
          <MetricCard label="Signals" value={String(signals.length)} delta={`${signals.filter((s) => s.importance >= 0.8).length} high-importance`} />
        </Can>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Can permission="can_view_leads">
          <Card title="Lead funnel" action={<Link href="/sales" className="text-xs text-brand-500">Sales</Link>}>
            <div className="space-y-2">
              {sales && Object.entries(sales.leads.by_status).map(([status, count]) => (
                <div key={status} className="flex items-center gap-3 text-sm">
                  <span className="w-24 text-xs text-slate-400">{status}</span>
                  <div className="h-2 flex-1 overflow-hidden rounded bg-surface">
                    <div className="h-full bg-brand-600" style={{ width: `${(count / Math.max(1, sales.leads.total)) * 100}%` }} />
                  </div>
                  <span className="w-6 text-right text-xs text-slate-300">{count}</span>
                </div>
              ))}
            </div>
          </Card>
        </Can>

        <Can permission="can_view_health">
          <Card title="Platform health" action={health ? <StatusBadge status={health.overall} /> : null}>
            <div className="grid grid-cols-2 gap-2">
              {(health?.dependencies ?? []).slice(0, 8).map((d) => (
                <div key={d.name} className="flex items-center justify-between rounded-lg bg-surface px-2 py-1 text-xs">
                  <span className="text-slate-300">{d.name}</span>
                  <StatusBadge status={d.state} />
                </div>
              ))}
            </div>
          </Card>
        </Can>

        <Card title="Live activity" action={<StatusBadge status={status === "live" ? "active" : "pending"} />}>
          <ol className="space-y-1.5">
            {events.slice(0, 8).map((e, i) => (
              <li key={i} className="flex items-center justify-between border-b border-surface-border pb-1 text-xs">
                <span className="text-slate-300">{e.type.replace(/^(ai|execution|intel)\./, "").replace(/\./g, " ")}</span>
                <span className="text-slate-600">{new Date(e.timestamp).toLocaleTimeString()}</span>
              </li>
            ))}
            {events.length === 0 && <li className="py-4 text-center text-xs text-slate-500">Waiting for events…</li>}
          </ol>
        </Card>
      </div>
    </div>
  );
}
