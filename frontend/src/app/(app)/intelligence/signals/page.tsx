"use client";

import { useEffect, useMemo, useState } from "react";
import { signalsApi } from "@/lib/api/intelligence-services";
import type { SignalDto } from "@/lib/api/intelligence-types";
import { Card, Badge } from "@/components/ui";
import { Confidence } from "@/components/intelligence/IntelNav";

const CATEGORY_ICON: Record<string, string> = {
  funding: "💰", hiring: "📈", leadership_change: "👤", email: "📧", news: "📰",
  technology: "🛠️", intent: "🎯", meeting: "📅", call: "📞", campaign: "📣",
};

// Signals timeline (Part 2, 15).
export default function SignalsPage() {
  const [signals, setSignals] = useState<SignalDto[]>([]);
  const [category, setCategory] = useState("");

  useEffect(() => {
    void signalsApi.recent().then(setSignals);
  }, []);

  const categories = useMemo(() => Array.from(new Set(signals.map((s) => s.category))), [signals]);
  const filtered = category ? signals.filter((s) => s.category === category) : signals;

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <select value={category} onChange={(e) => setCategory(e.target.value)} className="rounded-lg border border-surface-border bg-surface px-3 py-1.5 text-sm text-slate-200">
          <option value="">All categories</option>
          {categories.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <span className="text-xs text-slate-500">{filtered.length} signals</span>
      </div>

      <Card title="Signal timeline">
        <ol className="relative border-l border-surface-border pl-6">
          {filtered.map((s) => (
            <li key={s.id} className="mb-5 last:mb-0">
              <span className="absolute -left-[13px] flex h-6 w-6 items-center justify-center rounded-full bg-surface text-xs">{CATEGORY_ICON[s.category] ?? "•"}</span>
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2 text-sm font-medium text-white">
                    {s.title}
                    {s.ai_generated && <Badge>AI</Badge>}
                    {s.importance >= 0.8 && <Badge tone="warning">high</Badge>}
                  </div>
                  <div className="text-xs text-slate-500">{s.summary}</div>
                  <div className="mt-1 text-[10px] text-slate-600">{s.source} · {s.subject_type} {s.subject_id} · {new Date(s.signal_time).toLocaleString()}</div>
                </div>
                <Confidence value={s.confidence} />
              </div>
            </li>
          ))}
        </ol>
      </Card>
    </div>
  );
}
