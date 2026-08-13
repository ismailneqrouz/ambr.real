"use client";

import { useEffect, useState } from "react";
import { adminApi } from "@/lib/api/admin-services";
import { Card, Badge } from "@/components/ui";

// Module / dependency map (Part 2) — the microservice-ready boundaries made visible.
export default function ModulesPage() {
  const [modules, setModules] = useState<Array<{ name: string; boundary: string; depends_on: string[] }>>([]);

  useEffect(() => {
    void adminApi.modules().then(setModules);
  }, []);

  return (
    <div className="space-y-4">
      <p className="text-xs text-slate-500">
        AMBR is a modular monolith with explicit boundaries. Each module could become an independent service by extracting its manifest, API prefix, and events — its dependencies are already named.
      </p>
      <Card title="Modules & dependencies">
        <div className="space-y-3">
          {modules.map((m) => (
            <div key={m.name} className="rounded-xl border border-surface-border bg-surface p-4">
              <div className="flex items-center justify-between">
                <span className="font-medium text-white">{m.name}</span>
                <Badge>boundary: {m.boundary}</Badge>
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-1.5">
                <span className="text-xs text-slate-500">depends on</span>
                {m.depends_on.map((d) => (
                  <span key={d} className="rounded-lg bg-surface-soft px-2 py-0.5 text-xs text-slate-400">{d}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
