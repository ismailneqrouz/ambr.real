"use client";

import { useEffect, useState } from "react";
import { adminApi, type HealthOverview } from "@/lib/api/admin-services";
import { Card, MetricCard, StatusBadge } from "@/components/ui";

// Enterprise Admin Center overview — platform health + module map at a glance.
export default function AdminOverview() {
  const [health, setHealth] = useState<HealthOverview | null>(null);

  useEffect(() => {
    void adminApi.health().then(setHealth);
  }, []);

  if (!health) return <div className="text-slate-400">Loading admin center…</div>;

  const healthy = health.dependencies.filter((d) => d.state === "healthy").length;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-4">
        <MetricCard label="Overall health" value={health.overall} tone={health.overall === "healthy" ? "success" : "warning"} />
        <MetricCard label="Dependencies healthy" value={`${healthy}/${health.dependencies.length}`} />
        <MetricCard label="Modules" value={String(health.module_count)} delta="microservice-ready boundaries" />
        <MetricCard label="Isolation" value="tenant + workspace" delta="enforced in every repository" />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="External dependencies">
          <div className="grid gap-2 sm:grid-cols-2">
            {health.dependencies.map((d) => (
              <div key={d.name} className="flex items-center justify-between rounded-lg bg-surface px-3 py-2 text-sm">
                <span className="text-slate-300">{d.name}</span>
                <span className="flex items-center gap-2">
                  <span className="text-xs text-slate-500">{d.latency_ms}ms</span>
                  <StatusBadge status={d.state} />
                </span>
              </div>
            ))}
          </div>
        </Card>

        <Card title="Module health">
          <div className="space-y-2">
            {health.modules.map((m) => (
              <div key={m.name} className="flex items-center justify-between rounded-lg bg-surface px-3 py-2 text-sm">
                <div>
                  <span className="text-slate-200">{m.name}</span>
                  <span className="ml-2 text-xs text-slate-500">→ {m.boundary}</span>
                </div>
                <StatusBadge status={m.state} />
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="rounded-xl border border-surface-border bg-surface-soft p-4 text-xs text-slate-500">
        AMBR runs as a modular monolith with explicit microservice boundaries. Each module declares its dependencies, events, and API prefix — extract one (its manifest + API + events) to a service without redesign.
      </div>
    </div>
  );
}
