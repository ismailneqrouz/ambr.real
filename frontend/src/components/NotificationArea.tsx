"use client";

// Notification Center (Part 15). Categorized, realtime-aware. Loads recent
// notifications from the backend and increments a live badge as control-plane /
// execution / approval events arrive over the shared WebSocket — no polling.

import { useEffect, useMemo, useState } from "react";
import { notificationService } from "@/lib/api/services";
import type { AppNotification } from "@/lib/api/types";
import { useRealtimeEvent } from "@/providers/RealtimeProvider";

const LEVEL_COLOR: Record<string, string> = {
  info: "text-sky-400",
  success: "text-emerald-400",
  warning: "text-amber-400",
  error: "text-red-400",
};

// Map a realtime event type to a notification category + human line.
function categorize(type: string): { category: string; title: string; level: AppNotification["level"] } {
  if (type.startsWith("ai.execution") || type.startsWith("execution.")) return { category: "Execution", title: type.replace(/[._]/g, " "), level: type.includes("failed") ? "error" : "info" };
  if (type.startsWith("approval") || type.includes("approval")) return { category: "Approvals", title: "Approval activity", level: "warning" };
  if (type.startsWith("ai.")) return { category: "AI", title: type.replace(/[._]/g, " "), level: "info" };
  if (type.startsWith("intel.")) return { category: "Intelligence", title: type.replace(/[._]/g, " "), level: "info" };
  if (type.startsWith("automation")) return { category: "Automation", title: "Automation triggered", level: "info" };
  return { category: "System", title: type, level: "info" };
}

interface LiveNote {
  id: string;
  title: string;
  category: string;
  level: AppNotification["level"];
  time: string;
}

export function NotificationArea() {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState<AppNotification[]>([]);
  const [live, setLive] = useState<LiveNote[]>([]);
  const [seen, setSeen] = useState(0);

  useEffect(() => {
    void notificationService.list().then(setItems);
  }, []);

  useRealtimeEvent("", (event) => {
    const c = categorize(event.type);
    if (event.type.endsWith("heartbeat") || event.type.endsWith("connected")) return;
    setLive((prev) => [{ id: `${event.type}-${event.timestamp}`, title: c.title, category: c.category, level: c.level, time: event.timestamp }, ...prev].slice(0, 30));
  });

  const unread = items.filter((n) => !n.read).length + Math.max(0, live.length - seen);

  const grouped = useMemo(() => {
    const g: Record<string, LiveNote[]> = {};
    for (const n of live) (g[n.category] ??= []).push(n);
    return g;
  }, [live]);

  return (
    <div className="relative">
      <button
        onClick={() => { setOpen((v) => !v); setSeen(live.length); }}
        className="relative flex h-9 w-9 items-center justify-center rounded-lg border border-surface-border bg-surface text-slate-300 hover:border-brand-500"
        aria-label="Notifications"
      >
        🔔
        {unread > 0 && (
          <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-semibold text-white">
            {unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 z-20 mt-2 w-96 rounded-xl border border-surface-border bg-surface-soft shadow-xl">
          <div className="border-b border-surface-border px-4 py-2 text-sm font-medium text-white">Notifications</div>
          <div className="max-h-[28rem] overflow-y-auto">
            {items.map((n) => (
              <div key={n.id} className={`border-b border-surface-border px-4 py-3 ${n.read ? "opacity-60" : ""}`}>
                <div className={`text-sm font-medium ${LEVEL_COLOR[n.level]}`}>{n.title}</div>
                <div className="text-xs text-slate-400">{n.body}</div>
              </div>
            ))}
            {Object.entries(grouped).map(([category, notes]) => (
              <div key={category}>
                <div className="bg-surface px-4 py-1.5 text-[10px] font-semibold uppercase tracking-wide text-slate-500">{category} · live</div>
                {notes.slice(0, 6).map((n) => (
                  <div key={n.id} className="border-b border-surface-border px-4 py-2">
                    <div className={`text-xs ${LEVEL_COLOR[n.level]}`}>{n.title}</div>
                    <div className="text-[10px] text-slate-600">{new Date(n.time).toLocaleTimeString()}</div>
                  </div>
                ))}
              </div>
            ))}
            {items.length === 0 && live.length === 0 && (
              <div className="px-4 py-6 text-center text-sm text-slate-500">All caught up</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
