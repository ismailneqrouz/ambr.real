"use client";

import { useEffect, useMemo, useState } from "react";
import { dealsApi } from "@/lib/api/domain-services";
import type { Deal } from "@/lib/api/domain-types";

const STAGES = ["DISCOVERY", "QUALIFICATION", "MEETING", "PROPOSAL", "NEGOTIATION"];
const fmt = (n: number) => `$${(n / 1000).toFixed(0)}k`;

// Kanban-style pipeline board grouped by deal stage.
export default function PipelinePage() {
  const [deals, setDeals] = useState<Deal[]>([]);

  useEffect(() => {
    void dealsApi.list().then(setDeals);
  }, []);

  const byStage = useMemo(() => {
    const map: Record<string, Deal[]> = {};
    for (const stage of STAGES) map[stage] = [];
    for (const deal of deals) if (map[deal.stage]) map[deal.stage].push(deal);
    return map;
  }, [deals]);

  return (
    <div className="flex gap-4 overflow-x-auto pb-2">
      {STAGES.map((stage) => {
        const items = byStage[stage] ?? [];
        const total = items.reduce((s, d) => s + d.value, 0);
        return (
          <div key={stage} className="w-64 flex-shrink-0">
            <div className="mb-2 flex items-center justify-between px-1">
              <span className="text-xs font-semibold uppercase tracking-wide text-slate-400">{stage}</span>
              <span className="text-xs text-slate-500">{fmt(total)}</span>
            </div>
            <div className="space-y-2">
              {items.map((d) => (
                <div key={d.id} className="rounded-xl border border-surface-border bg-surface-soft p-3">
                  <div className="text-sm font-medium text-white">{d.company_id ?? d.id.slice(0, 12)}</div>
                  <div className="mt-1 flex items-center justify-between text-xs text-slate-500">
                    <span>{Math.round(d.probability * 100)}% prob</span>
                    <span className="font-medium text-slate-300">{fmt(d.value)}</span>
                  </div>
                </div>
              ))}
              {items.length === 0 && (
                <div className="rounded-xl border border-dashed border-surface-border p-4 text-center text-xs text-slate-600">
                  Empty
                </div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
