"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { researchApi, signalsApi } from "@/lib/api/intelligence-services";
import { intelligenceApi } from "@/lib/api/intelligence-services";
import type { ResearchRequest, SignalDto, UnifiedIntelligence } from "@/lib/api/intelligence-types";
import { Card, Stat, Badge } from "@/components/ui";
import { Confidence } from "@/components/intelligence/IntelNav";

export default function IntelligenceDashboard() {
  const [signals, setSignals] = useState<SignalDto[]>([]);
  const [research, setResearch] = useState<ResearchRequest[]>([]);
  const [unified, setUnified] = useState<UnifiedIntelligence | null>(null);

  useEffect(() => {
    void signalsApi.recent().then(setSignals);
    void researchApi.list().then(setResearch);
    void intelligenceApi.unified("lead", "lead_1").then(setUnified);
  }, []);

  const highImportance = signals.filter((s) => s.importance >= 0.8).length;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-4">
        <Stat label="Signals collected" value={String(signals.length)} hint={`${highImportance} high-importance`} />
        <Stat label="Intelligence facets" value={String(unified?.facet_count ?? "—")} hint="on the sample lead" />
        <Stat label="Overall confidence" value={unified ? `${Math.round(unified.confidence * 100)}%` : "—"} />
        <Stat label="Active research" value={String(research.filter((r) => r.status !== "completed").length)} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card title="Latest signals" action={<Link href="/intelligence/signals" className="text-xs text-brand-500">View all</Link>}>
          <div className="space-y-2">
            {signals.slice(0, 6).map((s) => (
              <div key={s.id} className="flex items-start justify-between border-b border-surface-border pb-2 text-sm">
                <div>
                  <div className="text-slate-200">{s.title}</div>
                  <div className="text-xs text-slate-500">{s.source} · {s.category}{s.ai_generated ? " · AI" : ""}</div>
                </div>
                <Confidence value={s.confidence} />
              </div>
            ))}
          </div>
        </Card>

        <Card title="Top scores" action={<Link href="/intelligence/entity" className="text-xs text-brand-500">Explore</Link>}>
          <div className="space-y-2">
            {unified && Object.entries(unified.scores).slice(0, 6).map(([name, s]) => (
              <div key={name} className="flex items-center gap-3">
                <span className="w-32 text-xs text-slate-400">{name.replace(/_/g, " ")}</span>
                <div className="h-2 flex-1 overflow-hidden rounded bg-surface">
                  <div className="h-full bg-brand-600" style={{ width: `${s.value * 100}%` }} />
                </div>
                <span className="w-8 text-right text-xs text-slate-300">{Math.round(s.value * 100)}</span>
              </div>
            ))}
          </div>
        </Card>

        <Card title="Research" action={<Link href="/intelligence/research" className="text-xs text-brand-500">Status</Link>}>
          <div className="space-y-2">
            {research.map((r) => (
              <div key={r.id} className="flex items-center justify-between border-b border-surface-border pb-2 text-sm">
                <div>
                  <div className="text-slate-200">{r.research_type.replace(/_/g, " ")}</div>
                  <div className="text-xs text-slate-500">{r.subject_type} {r.subject_id}</div>
                </div>
                <Badge tone={r.status === "completed" ? "success" : r.status === "running" ? "warning" : "default"}>{r.status}</Badge>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="rounded-xl border border-surface-border bg-surface-soft p-4 text-xs text-slate-500">
        AMBR is the intelligence backbone. CrewAI research agents ask <span className="text-slate-300">&ldquo;give me the current context&rdquo;</span> and, when done, <span className="text-slate-300">&ldquo;store these validated updates&rdquo;</span>. AMBR stores, versions, connects, and serves every piece of intelligence — it never fabricates it.
      </div>
    </div>
  );
}
