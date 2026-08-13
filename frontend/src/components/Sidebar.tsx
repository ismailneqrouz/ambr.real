"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { NAV_ITEMS, type NavItem } from "@/components/navigation";
import { usePermissions } from "@/hooks/usePermissions";
import { sdk } from "@/lib/sdk";

const GROUP_LABEL: Record<NavItem["group"], string> = {
  workspace: "Workspace",
  ai: "AI Operations",
  admin: "Administration",
};

export function Sidebar() {
  const pathname = usePathname();
  const { can } = usePermissions();

  // Permission-aware: only modules the role can access are shown.
  const visible = NAV_ITEMS.filter((item) => can(item.permission));
  const groups: NavItem["group"][] = ["workspace", "ai", "admin"];

  return (
    <aside className="flex w-60 flex-col border-r border-surface-border bg-surface-soft">
      <div className="flex h-14 items-center gap-2 border-b border-surface-border px-4">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-sm font-bold text-white">A</div>
        <div>
          <div className="text-sm font-semibold text-white">AMBR</div>
          <div className="text-[10px] uppercase tracking-wider text-slate-500">Revenue OS</div>
        </div>
      </div>

      <nav className="flex-1 space-y-4 overflow-y-auto p-3">
        {groups.map((group) => {
          const items = visible.filter((i) => i.group === group);
          if (items.length === 0) return null;
          return (
            <div key={group}>
              <div className="mb-1 px-3 text-[10px] font-semibold uppercase tracking-wider text-slate-600">{GROUP_LABEL[group]}</div>
              <div className="space-y-0.5">
                {items.map((item) => {
                  const active = pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href));
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition ${active ? "bg-brand-600/15 text-white" : "text-slate-400 hover:bg-surface hover:text-slate-200"}`}
                    >
                      <span className="text-base">{item.icon}</span>
                      <span>{item.label}</span>
                    </Link>
                  );
                })}
              </div>
            </div>
          );
        })}
      </nav>

      <button
        onClick={() => sdk.ui.command()}
        className="m-3 flex items-center justify-between rounded-lg border border-surface-border px-3 py-2 text-xs text-slate-500 hover:border-brand-500"
      >
        <span>Command palette</span>
        <kbd className="rounded bg-surface-border px-1.5 py-0.5 text-[10px]">⌘K</kbd>
      </button>
    </aside>
  );
}
