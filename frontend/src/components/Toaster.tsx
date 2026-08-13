"use client";

// Toast host — subscribes to the UI bus and renders transient notifications
// triggered by `sdk.ui.notify(...)` from anywhere in the app.

import { useEffect, useState } from "react";
import { uiBus, type ToastPayload } from "@/lib/sdk/bus";

interface Toast extends ToastPayload {
  id: number;
}

const LEVEL: Record<string, string> = {
  info: "border-sky-500/40 bg-sky-500/10 text-sky-200",
  success: "border-emerald-500/40 bg-emerald-500/10 text-emerald-200",
  warning: "border-amber-500/40 bg-amber-500/10 text-amber-200",
  error: "border-red-500/40 bg-red-500/10 text-red-200",
};

export function Toaster() {
  const [toasts, setToasts] = useState<Toast[]>([]);

  useEffect(() => {
    return uiBus.on("toast", (payload) => {
      const toast: Toast = { id: Date.now() + Math.random(), ...(payload as ToastPayload) };
      setToasts((t) => [...t, toast]);
      setTimeout(() => setToasts((t) => t.filter((x) => x.id !== toast.id)), 4000);
    });
  }, []);

  return (
    <div className="fixed bottom-4 right-4 z-50 flex w-80 flex-col gap-2">
      {toasts.map((t) => (
        <div key={t.id} className={`rounded-xl border p-3 shadow-lg ${LEVEL[t.level ?? "info"]}`}>
          <div className="text-sm font-medium">{t.title}</div>
          {t.body && <div className="mt-0.5 text-xs opacity-80">{t.body}</div>}
        </div>
      ))}
    </div>
  );
}
