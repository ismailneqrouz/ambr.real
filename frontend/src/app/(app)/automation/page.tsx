"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { opsExecutionsApi, opsMetricsApi, opsQueuesApi } from "@/lib/api/operations-services";
import type { ExecutionSummary, OpsMetrics, QueueSnapshot } from "@/lib/api/operations-types";
import { Card, Stat } from "@/components/ui";
import { ExecBadge } from "@/components/operations/OpsNav";

export default function ExecutionCenter() {
  const [executions, setExecutions] = useState<ExecutionSummary[]>([]);
  const [queues, setQueues] = useState<QueueSnapshot[]>([]);
  const [metrics, setMetrics] = useState<OpsMetrics | null>(null);

  useEffect(() => {
    void opsExecutionsApi.list().then(setExecutions);
    void opsQueuesApi.list().then(setQueues);
    void opsMetricsApi.overview().then(setMetrics);
  }, []);

  const running = executions.filter((e) => e.status === "RUNNING").length;
  const waiting = executions.filter((e) => ["WAITING_APPROVAL", "BLOCKED"].includes(e.status)).length;
  const totalPending = queues.reduce((s, q) => s + q.pending, 0);

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-4">
        <Stat label="Running" value={String(running)} hint={`${totalPending} queued`} />
        <Stat label="Waiting / blocked" value={String(waiting)} />
        <Stat label="Success rate" value={metrics ? `${Math.round(metrics.success_rate * 100)}%` : "—"} />
        <Stat label="Spend" value={metrics ? `$${metrics.total_cost_usd.toFixed(2)}` : "—"} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card title="Recent executions" action={<Link href="/automation/executions" className="text-xs text-brand-500">View all</Link>}>
          <div className="space-y-2">
            {executions.slice(0, 6).map((e) => (
              <div key={e.id} className="flex items-center justify-between border-b border-surface-border pb-2 text-sm">
                <div>
                  <div className="text-slate-200">{e.execution_type}</div>
                  <div className="text-xs text-slate-500">{e.queue} · {e.trigger}{e.ai_execution_id ? " · AI" : ""}</div>
                </div>
                <ExecBadge state={e.status} />
              </div>
            ))}
          </div>
        </Card>

        <Card title="Queues" action={<Link href="/automation/queues" className="text-xs text-brand-500">Dashboard</Link>}>
          <div className="space-y-2">
            {queues.filter((q) => q.total > 0).map((q) => (
              <div key={q.queue} className="flex items-center gap-3 text-sm">
                <span className="w-24 text-slate-400">{q.queue}</span>
                <div className="flex flex-1 gap-1 text-xs">
                  <span className="rounded bg-sky-500/15 px-1.5 text-sky-400">{q.running} run</span>
                  <span className="rounded bg-slate-500/15 px-1.5 text-slate-300">{q.pending} pend</span>
                  {q.failed > 0 && <span className="rounded bg-red-500/15 px-1.5 text-red-400">{q.failed} fail</span>}
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card title="Executions by type">
          <div className="space-y-2">
            {metrics && Object.entries(metrics.by_type).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([type, n]) => (
              <div key={type} className="flex items-center gap-3">
                <span className="w-32 truncate text-xs text-slate-400">{type}</span>
                <div className="h-3 flex-1 overflow-hidden rounded bg-surface">
                  <div className="h-full bg-brand-600" style={{ width: `${(n / metrics.total) * 100}%` }} />
                </div>
                <span className="w-6 text-right text-xs text-slate-300">{n}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="rounded-xl border border-surface-border bg-surface-soft p-4 text-xs text-slate-500">
        Everything in AMBR is an execution. The Execution OS decides WHEN / WHAT / WHY to run, coordinates dependencies, queues and prioritizes work, pauses for approvals, and dispatches the doing — AI work to the control plane (CrewAI), CRM work to the domains. It does not reason and does not run workflows itself.
      </div>
    </div>
  );
}
