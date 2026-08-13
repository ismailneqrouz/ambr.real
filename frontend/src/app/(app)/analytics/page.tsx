"use client";

import { Card, Stat } from "@/components/ui";

// Simple inline bar chart (no chart dependency in the shell). Real analytics are
// served by the Sales Intelligence layer in a later phase.
const WEEKS = [
  { label: "W27", value: 62 },
  { label: "W28", value: 71 },
  { label: "W29", value: 58 },
  { label: "W30", value: 84 },
  { label: "W31", value: 92 },
];

export default function AnalyticsPage() {
  const max = Math.max(...WEEKS.map((w) => w.value));
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-4">
        <Stat label="AI executions (mo.)" value="12,480" hint="+18% vs last month" />
        <Stat label="Meetings booked" value="214" />
        <Stat label="Pipeline created" value="$1.9M" />
        <Stat label="AI cost (mo.)" value="$1,240" hint="budget $2,500" />
      </div>
      <Card title="Weekly agent executions">
        <div className="flex h-48 items-end gap-4 pt-4">
          {WEEKS.map((w) => (
            <div key={w.label} className="flex flex-1 flex-col items-center gap-2">
              <div
                className="w-full rounded-t bg-brand-600"
                style={{ height: `${(w.value / max) * 100}%` }}
              />
              <span className="text-xs text-slate-500">{w.label}</span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
