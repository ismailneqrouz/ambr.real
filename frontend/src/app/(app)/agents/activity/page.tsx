"use client";

import { Card } from "@/components/ui";
import { useRealtime } from "@/providers/RealtimeProvider";

const ICON: Record<string, string> = {
  "ai.execution.started": "▶️",
  "ai.execution.completed": "✅",
  "ai.execution.failed": "❌",
  "ai.workflow.started": "⚙️",
  "ai.approval.requested": "🔔",
  "ai.cost.updated": "💰",
  "ai.health.changed": "🩺",
  "execution.completed": "✅",
  "automation.triggered": "🤖",
};

// Live activity feed — now reads from the shared app-wide realtime connection
// (Part 25 dedup: no second WebSocket). Streams every control-plane + execution
// event without polling.
export default function ActivityFeed() {
  const { events, status } = useRealtime();

  return (
    <Card
      title="Live activity"
      action={
        <span className={`flex items-center gap-1.5 text-xs ${status === "live" ? "text-emerald-400" : "text-slate-500"}`}>
          <span className={`h-2 w-2 rounded-full ${status === "live" ? "bg-emerald-400" : "bg-slate-500"}`} />
          {status}
        </span>
      }
    >
      {events.length === 0 ? (
        <div className="py-8 text-center text-sm text-slate-500">Waiting for control-plane events…</div>
      ) : (
        <ol className="space-y-2">
          {events.map((e, i) => (
            <li key={i} className="flex items-center gap-3 border-b border-surface-border pb-2 text-sm">
              <span>{ICON[e.type] ?? "•"}</span>
              <span className="flex-1 text-slate-200">{e.type.replace(/^(ai|execution|automation)\./, "").replace(/\./g, " ")}</span>
              <span className="text-xs text-slate-500">{new Date(e.timestamp).toLocaleTimeString()}</span>
            </li>
          ))}
        </ol>
      )}
    </Card>
  );
}
