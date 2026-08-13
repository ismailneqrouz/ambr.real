"use client";

import { useState } from "react";
import { useAuth } from "@/lib/auth/context";

export function WorkspaceSwitcher() {
  const { me, activeWorkspace, selectWorkspace } = useAuth();
  const [open, setOpen] = useState(false);
  if (!me) return null;

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-2 rounded-lg border border-surface-border bg-surface px-3 py-1.5 text-sm text-slate-200 hover:border-brand-500"
      >
        <span className="flex h-5 w-5 items-center justify-center rounded bg-brand-600/20 text-xs text-brand-500">
          {activeWorkspace?.name.charAt(0) ?? "?"}
        </span>
        {activeWorkspace?.name ?? "Select workspace"}
        <span className="text-slate-500">▾</span>
      </button>

      {open && (
        <div className="absolute z-20 mt-2 w-56 rounded-xl border border-surface-border bg-surface-soft p-1 shadow-xl">
          {me.workspaces.map((ws) => (
            <button
              key={ws.id}
              onClick={() => {
                selectWorkspace(ws.id);
                setOpen(false);
              }}
              className={`flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm ${
                ws.id === activeWorkspace?.id
                  ? "bg-brand-600/15 text-white"
                  : "text-slate-300 hover:bg-surface"
              }`}
            >
              <span className="flex h-5 w-5 items-center justify-center rounded bg-brand-600/20 text-xs text-brand-500">
                {ws.name.charAt(0)}
              </span>
              <span className="flex-1">{ws.name}</span>
              <span className="text-[10px] text-slate-500">/{ws.slug}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
