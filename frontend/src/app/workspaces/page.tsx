"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth/context";

// Workspace selector — shown after login when a user belongs to several
// workspaces. Selecting one binds it as the active workspace (X-Workspace-ID).
export default function WorkspacesPage() {
  const { me, loading, selectWorkspace } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !me) router.replace("/login");
  }, [loading, me, router]);

  if (loading || !me) {
    return <div className="flex h-screen items-center justify-center text-slate-400">Loading…</div>;
  }

  function choose(id: string) {
    selectWorkspace(id);
    router.replace("/dashboard");
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-16">
      <h1 className="mb-1 text-2xl font-semibold text-white">Choose a workspace</h1>
      <p className="mb-8 text-sm text-slate-400">
        Signed in as {me.user.name} · {me.tenant_id}
      </p>

      <div className="grid gap-4 sm:grid-cols-2">
        {me.workspaces.map((ws) => (
          <button
            key={ws.id}
            onClick={() => choose(ws.id)}
            className="group rounded-2xl border border-surface-border bg-surface-soft p-5 text-left transition hover:border-brand-500"
          >
            <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-brand-600/20 text-brand-500">
              {ws.name.charAt(0)}
            </div>
            <div className="font-medium text-white">{ws.name}</div>
            <div className="text-xs text-slate-500">/{ws.slug}</div>
          </button>
        ))}
      </div>
    </div>
  );
}
