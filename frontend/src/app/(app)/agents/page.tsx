"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { aiCostApi, aiExecutionsApi, aiHealthApi } from "@/lib/api/ai-services";
import type { CostSummary, ExecutionSummary, HealthOverview } from "@/lib/api/ai-types";
import { Card, Stat } from "@/components/ui";
import { StateBadge } from "@/components/ai/AiNav";

export default function AiControlCenter() {
  const [executions, setExecutions] = useState<ExecutionSummary[]>([]);
  const [cost, setCost] = useState<CostSummary | null>(null);
  const [health, setHealth] = useState<HealthOverview | null>(null);

  useEffect(() => {
    void aiExecutionsApi.list().then(setExecutions);
    void aiCostApi.summary().then(setCost);
    void aiHealthApi.overview().then(setHealth);
  }, []);

  const running = executions.filter((e) => e.status === "RUNNING").length;
  const waiting = executions.filter((e) => e.status === "WAITING").length;
  const failed = executions.filter((e) => e.status === "FAILED").length;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-4">
        <Stat label="Running" value={String(running)} hint={`${executions.length} total today`} />
        <Stat label="Awaiting approval" value={String(waiting)} />
        <Stat label="Failures" value={String(failed)} />
        <Stat label="Spend today" value={cost ? `$${cost.daily_usd.toFixed(2)}` : "—"} hint={cost ? `of $${cost.daily_budget_usd.toFixed(0)} budget` : ""} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card title="Recent executions" action={<Link href="/agents/executions" className="text-xs text-brand-500">View all</Link>}>
          <div className="space-y-2">
            {executions.slice(0, 5).map((e) => (
              <div key={e.id} className="flex items-center justify-between border-b border-surface-border pb-2 text-sm">
                <div>
                  <div className="text-slate-200">{e.agent_name}</div>
                  <div className="text-xs text-slate-500">{e.id} · {e.tokens} tok · ${e.cost_usd.toFixed(3)}</div>
                </div>
                <StateBadge state={e.status} />
              </div>
            ))}
          </div>
        </Card>

        <Card title="Platform health" action={health ? <StateBadge state={health.overall} /> : null}>
          <div className="grid grid-cols-2 gap-2">
            {(health?.dependencies ?? []).slice(0, 8).map((d) => (
              <div key={d.name} className="flex items-center justify-between rounded-lg bg-surface px-2 py-1 text-xs">
                <span className="text-slate-300">{d.name}</span>
                <StateBadge state={d.state} />
              </div>
            ))}
          </div>
        </Card>

        <Card title="Cost by dimension">
          <div className="space-y-2">
            {cost && Object.entries(cost.by_dimension).filter(([, v]) => v > 0).map(([dim, v]) => (
              <div key={dim} className="flex items-center gap-3">
                <span className="w-20 text-xs text-slate-400">{dim}</span>
                <div className="h-3 flex-1 overflow-hidden rounded bg-surface">
                  <div className="h-full bg-brand-600" style={{ width: `${(v / cost.total_usd) * 100}%` }} />
                </div>
                <span className="w-14 text-right text-xs text-slate-300">${v.toFixed(1)}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="rounded-xl border border-surface-border bg-surface-soft p-4 text-xs text-slate-500">
        AMBR is the control plane. CrewAI performs reasoning; Temporal orchestrates workflows. Nothing here bypasses the AI Control Plane — every execution passes permission, budget, context-firewall, and policy gates before dispatch.
      </div>
    </div>
  );
}
