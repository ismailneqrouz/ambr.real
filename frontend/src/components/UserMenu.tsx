"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth/context";

export function UserMenu() {
  const { me, logout } = useAuth();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  if (!me) return null;

  const initials = me.user.name
    .split(" ")
    .map((p) => p.charAt(0))
    .join("")
    .slice(0, 2);

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-600 text-sm font-semibold text-white"
      >
        {initials}
      </button>

      {open && (
        <div className="absolute right-0 z-20 mt-2 w-56 rounded-xl border border-surface-border bg-surface-soft p-1 shadow-xl">
          <div className="px-3 py-2">
            <div className="text-sm font-medium text-white">{me.user.name}</div>
            <div className="text-xs text-slate-500">{me.user.email}</div>
          </div>
          <div className="my-1 border-t border-surface-border" />
          <div className="px-3 py-1.5 text-[11px] uppercase tracking-wide text-slate-500">
            {me.permissions.length} permissions
          </div>
          <button
            onClick={() => {
              logout();
              router.replace("/login");
            }}
            className="mt-1 w-full rounded-lg px-3 py-2 text-left text-sm text-red-300 hover:bg-surface"
          >
            Sign out
          </button>
        </div>
      )}
    </div>
  );
}
