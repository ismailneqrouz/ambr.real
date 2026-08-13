"use client";

import { usePathname } from "next/navigation";
import { NAV_ITEMS } from "@/components/navigation";
import { WorkspaceSwitcher } from "@/components/WorkspaceSwitcher";
import { NotificationArea } from "@/components/NotificationArea";
import { UserMenu } from "@/components/UserMenu";
import { useRealtime } from "@/providers/RealtimeProvider";
import { sdk } from "@/lib/sdk";

const STATUS = {
  live: { color: "bg-emerald-400", label: "Live" },
  connecting: { color: "bg-amber-400", label: "Connecting" },
  offline: { color: "bg-slate-500", label: "Offline" },
} as const;

export function Header() {
  const pathname = usePathname();
  const { status } = useRealtime();
  const current = NAV_ITEMS.find((n) => pathname.startsWith(n.href));

  // Breadcrumb trail from the path segments.
  const crumbs = pathname.split("/").filter(Boolean);

  return (
    <header className="flex h-14 items-center justify-between border-b border-surface-border bg-surface-soft px-5">
      <div className="min-w-0">
        <h1 className="truncate text-sm font-semibold text-white">{current?.label ?? "AMBR"}</h1>
        <nav className="flex items-center gap-1 text-[11px] text-slate-500">
          {crumbs.map((c, i) => (
            <span key={i} className="flex items-center gap-1">
              {i > 0 && <span className="text-slate-700">/</span>}
              <span className="capitalize">{c.replace(/-/g, " ")}</span>
            </span>
          ))}
        </nav>
      </div>

      <div className="flex items-center gap-3">
        {/* Command palette trigger (⌘K) */}
        <button
          onClick={() => sdk.ui.command()}
          className="hidden items-center gap-2 rounded-lg border border-surface-border bg-surface px-3 py-1.5 text-xs text-slate-400 hover:border-brand-500 sm:flex"
        >
          <span>🔍</span>
          <span>Search…</span>
          <kbd className="rounded bg-surface-border px-1.5 py-0.5 text-[10px] text-slate-400">⌘K</kbd>
        </button>

        {/* Realtime connection indicator */}
        <span className="hidden items-center gap-1.5 rounded-lg border border-surface-border bg-surface px-2.5 py-1.5 text-[11px] text-slate-400 md:flex" title={`Realtime: ${status}`}>
          <span className={`h-2 w-2 rounded-full ${STATUS[status].color} ${status === "live" ? "animate-pulse" : ""}`} />
          {STATUS[status].label}
        </span>

        <WorkspaceSwitcher />
        <NotificationArea />
        <UserMenu />
      </div>
    </header>
  );
}
