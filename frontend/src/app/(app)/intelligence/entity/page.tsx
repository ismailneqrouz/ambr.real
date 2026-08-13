"use client";

import { useEffect, useState } from "react";
import { intelligenceApi } from "@/lib/api/intelligence-services";
import { mockSubjects } from "@/lib/mock/intelligence-data";
import type { UnifiedIntelligence } from "@/lib/api/intelligence-types";
import { Card, Badge } from "@/components/ui";
import { Confidence, ScoreCard } from "@/components/intelligence/IntelNav";

// Entity intelligence viewer — the unified object an agent receives. Combines
// score explorer, profile viewer, predictions, recommendations, and confidence.
export default function EntityIntelligencePage() {
  const [subject, setSubject] = useState(mockSubjects[0]);
  const [u, setU] = useState<UnifiedIntelligence | null>(null);

  useEffect(() => {
    void intelligenceApi.unified(subject.type, subject.id).then(setU);
  }, [subject]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <select
          value={subject.id}
          onChange={(e) => setSubject(mockSubjects.find((s) => s.id === e.target.value)!)}
          className="rounded-lg border border-surface-border bg-surface px-3 py-1.5 text-sm text-slate-200"
        >
          {mockSubjects.map((s) => (
            <option key={s.id} value={s.id}>{s.label}</option>
          ))}
        </select>
        {u && (
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <span>{u.facet_count} facets · overall confidence</span>
            <Confidence value={u.confidence} />
          </div>
        )}
      </div>

      {!u ? (
        <div className="text-slate-400">Loading intelligence…</div>
      ) : (
        <>
          <Card title="Scores">
            <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
              {Object.entries(u.scores).map(([name, s]) => (
                <ScoreCard key={name} name={name} value={s.value} confidence={s.confidence} />
              ))}
            </div>
          </Card>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card title="Profiles">
              <div className="space-y-3">
                {Object.entries(u.profiles).map(([type, p]) => (
                  <div key={type} className="rounded-lg border border-surface-border bg-surface p-3">
                    <div className="mb-1 flex items-center justify-between">
                      <span className="text-sm font-medium text-white">{type.replace(/_/g, " ")}</span>
                      <div className="flex items-center gap-2">
                        <Badge>v{p.version}</Badge>
                        <Confidence value={p.confidence} />
                      </div>
                    </div>
                    <pre className="overflow-x-auto text-xs text-slate-400">{JSON.stringify(p.payload, null, 1)}</pre>
                  </div>
                ))}
              </div>
            </Card>

            <div className="space-y-6">
              <Card title="Predictions">
                <div className="space-y-2">
                  {Object.entries(u.predictions).map(([type, p]) => (
                    <div key={type} className="border-b border-surface-border pb-2">
                      <div className="flex items-center justify-between text-sm">
                        <span className="text-slate-200">{type.replace(/_/g, " ")}</span>
                        <span className="font-semibold text-brand-400">{Math.round(p.value * 100)}%</span>
                      </div>
                      <div className="text-xs text-slate-500">{p.explanation}</div>
                    </div>
                  ))}
                </div>
              </Card>

              <Card title="Recommendations">
                <div className="space-y-2">
                  {Object.entries(u.recommendations).map(([type, r]) => (
                    <div key={type} className="rounded-lg bg-surface p-2 text-sm">
                      <div className="text-xs uppercase tracking-wide text-slate-500">{type.replace(/_/g, " ")}</div>
                      <div className="text-slate-300">{String((r as Record<string, unknown>).action ?? (r as Record<string, unknown>).channel ?? JSON.stringify(r))}</div>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <Facet title="Company intelligence" data={u.company_intelligence} />
            <Facet title="Competitive intelligence" data={u.competitive_intelligence} />
            <Facet title="Digital footprint" data={u.digital_footprint} />
          </div>
        </>
      )}
    </div>
  );
}

function Facet({ title, data }: { title: string; data: { payload: Record<string, unknown>; confidence: number } | null }) {
  return (
    <Card title={title} action={data ? <Confidence value={data.confidence} /> : null}>
      {data ? (
        <pre className="overflow-x-auto text-xs text-slate-400">{JSON.stringify(data.payload, null, 1)}</pre>
      ) : (
        <div className="text-xs text-slate-600">No data yet.</div>
      )}
    </Card>
  );
}
