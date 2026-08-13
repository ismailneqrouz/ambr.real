"use client";

import { useEffect, useState } from "react";
import { opsAutomationsApi } from "@/lib/api/operations-services";
import type { Automation, AutomationTemplate } from "@/lib/api/operations-types";
import { Card, Badge } from "@/components/ui";

// Automations + templates (Parts 3, 4, 20). A lightweight step-flow view stands
// in for the future drag-and-drop builder.
export default function AutomationsPage() {
  const [automations, setAutomations] = useState<Automation[]>([]);
  const [templates, setTemplates] = useState<AutomationTemplate[]>([]);
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    void opsAutomationsApi.list().then(setAutomations);
    void opsAutomationsApi.templates().then(setTemplates);
  }, []);

  async function instantiate(key: string) {
    setBusy(key);
    try {
      const created = await opsAutomationsApi.fromTemplate(key);
      setAutomations((a) => [created, ...a]);
    } finally {
      setBusy(null);
    }
  }

  async function toggle(a: Automation) {
    const updated = await opsAutomationsApi.setEnabled(a.id, !a.enabled);
    setAutomations((list) => list.map((x) => (x.id === a.id ? updated : x)));
  }

  return (
    <div className="space-y-6">
      <Card title="Active automations">
        <div className="space-y-3">
          {automations.map((a) => (
            <div key={a.id} className="rounded-xl border border-surface-border bg-surface p-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-white">{a.name}</span>
                    <Badge tone={a.enabled ? "success" : "default"}>{a.enabled ? "enabled" : "disabled"}</Badge>
                    <span className="text-xs text-slate-500">ran {a.run_count}×</span>
                  </div>
                  <div className="mt-1 text-xs text-slate-500">
                    Trigger: <span className="text-slate-400">{a.trigger.kind}{a.trigger.event_type ? ` · ${a.trigger.event_type}` : ""}</span>
                    {a.condition && <span> · conditional</span>}
                  </div>
                </div>
                <button onClick={() => toggle(a)} className="rounded-lg border border-surface-border px-3 py-1 text-xs text-slate-300 hover:border-brand-500">
                  {a.enabled ? "Disable" : "Enable"}
                </button>
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-1.5">
                <Badge>{a.trigger.kind === "event" ? "🔔 event" : a.trigger.kind}</Badge>
                {a.steps.map((s, i) => (
                  <span key={i} className="flex items-center gap-1.5">
                    <span className="text-slate-600">→</span>
                    <span className="rounded-lg bg-surface-soft px-2 py-0.5 text-xs text-slate-300">
                      {s.execution_type}{s.requires_approval ? " ⏸" : ""}
                    </span>
                  </span>
                ))}
              </div>
            </div>
          ))}
          {automations.length === 0 && <div className="text-sm text-slate-500">No automations yet — instantiate one from a template below.</div>}
        </div>
      </Card>

      <Card title="Templates">
        <div className="grid gap-3 md:grid-cols-2">
          {templates.map((t) => (
            <div key={t.key} className="rounded-xl border border-surface-border bg-surface p-4">
              <div className="font-medium text-white">{t.name}</div>
              <p className="mt-1 text-xs text-slate-500">{t.description}</p>
              <div className="mt-2 text-[10px] uppercase tracking-wide text-slate-600">{t.steps.length} steps</div>
              <button
                onClick={() => instantiate(t.key)}
                disabled={busy === t.key}
                className="mt-3 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-brand-500 disabled:opacity-50"
              >
                {busy === t.key ? "Creating…" : "Use template"}
              </button>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
