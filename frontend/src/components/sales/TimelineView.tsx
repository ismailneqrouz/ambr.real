"use client";

import { useEffect, useState } from "react";
import { timelineApi } from "@/lib/api/domain-services";
import type { TimelineEntry } from "@/lib/api/domain-types";

const ICON: Record<string, string> = {
  created: "✨",
  enriched: "🧩",
  state_changed: "🔀",
  updated: "✏️",
  "email.sent": "📧",
  deleted: "🗑️",
};

// Universal timeline view — the frontend simply renders backend timeline entries.
export function TimelineView({ entityType, entityId }: { entityType: string; entityId: string }) {
  const [entries, setEntries] = useState<TimelineEntry[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    void timelineApi.forEntity(entityType, entityId).then((e) => {
      setEntries(e);
      setLoading(false);
    });
  }, [entityType, entityId]);

  if (loading) return <div className="text-sm text-slate-500">Loading timeline…</div>;
  if (entries.length === 0) return <div className="text-sm text-slate-500">No timeline events yet.</div>;

  return (
    <ol className="relative border-l border-surface-border pl-5">
      {entries.map((e) => (
        <li key={e.id} className="mb-5 last:mb-0">
          <span className="absolute -left-[9px] flex h-4 w-4 items-center justify-center rounded-full bg-surface text-[10px]">
            {ICON[e.event_type] ?? "•"}
          </span>
          <div className="text-sm font-medium text-white">
            {e.event_type.replace(/[._]/g, " ")}
            {typeof e.metadata.from === "string" && typeof e.metadata.to === "string" && (
              <span className="text-slate-400">
                {" "}
                — {String(e.metadata.from)} → {String(e.metadata.to)}
              </span>
            )}
          </div>
          <div className="text-xs text-slate-500">
            {new Date(e.timestamp).toLocaleString()} · {e.actor ?? "system"}
          </div>
        </li>
      ))}
    </ol>
  );
}
