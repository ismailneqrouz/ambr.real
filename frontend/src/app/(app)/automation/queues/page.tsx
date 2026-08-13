"use client";

import { useEffect, useState } from "react";
import { opsQueuesApi } from "@/lib/api/operations-services";
import type { QueueSnapshot } from "@/lib/api/operations-types";
import { Card } from "@/components/ui";

// Live queue dashboard + resource view (Parts 9, 10).
export default function QueuesPage() {
  const [queues, setQueues] = useState<QueueSnapshot[]>([]);

  useEffect(() => {
    void opsQueuesApi.list().then(setQueues);
    const timer = setInterval(() => void opsQueuesApi.list().then(setQueues), 5000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
      {queues.map((q) => {
        const active = q.running + q.pending + q.waiting;
        return (
          <Card key={q.queue} title={q.queue}>
            <div className="mb-3 flex items-end justify-between">
              <span className="text-2xl font-semibold text-white">{active}</span>
              <span className="text-xs text-slate-500">active · {q.total} total</span>
            </div>
            <div className="space-y-1.5 text-xs">
              <Bar label="Running" value={q.running} total={Math.max(1, q.total)} tone="bg-sky-500" />
              <Bar label="Pending" value={q.pending} total={Math.max(1, q.total)} tone="bg-slate-400" />
              <Bar label="Waiting" value={q.waiting} total={Math.max(1, q.total)} tone="bg-amber-500" />
              <Bar label="Retrying" value={q.retrying} total={Math.max(1, q.total)} tone="bg-amber-400" />
              <Bar label="Failed" value={q.failed} total={Math.max(1, q.total)} tone="bg-red-500" />
              <Bar label="Completed" value={q.completed} total={Math.max(1, q.total)} tone="bg-emerald-500" />
            </div>
          </Card>
        );
      })}
    </div>
  );
}

function Bar({ label, value, total, tone }: { label: string; value: number; total: number; tone: string }) {
  return (
    <div className="flex items-center gap-2">
      <span className="w-20 text-slate-500">{label}</span>
      <div className="h-2 flex-1 overflow-hidden rounded bg-surface">
        <div className={`h-full ${tone}`} style={{ width: `${(value / total) * 100}%` }} />
      </div>
      <span className="w-6 text-right text-slate-300">{value}</span>
    </div>
  );
}
