"use client";

import { SectionNav } from "@/components/SectionNav";

const TABS = [
  { label: "Dashboard", href: "/intelligence" },
  { label: "Entity Intelligence", href: "/intelligence/entity" },
  { label: "Signals", href: "/intelligence/signals" },
  { label: "Buying Committee", href: "/intelligence/committee" },
  { label: "Relationships", href: "/intelligence/relationships" },
  { label: "Research", href: "/intelligence/research" },
];

export function IntelNav() {
  return <SectionNav tabs={TABS} />;
}

// Confidence indicator: a small bar + label used across intelligence surfaces.
export function Confidence({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const tone = value >= 0.75 ? "bg-emerald-500" : value >= 0.5 ? "bg-amber-500" : "bg-red-500";
  return (
    <span className="inline-flex items-center gap-1.5" title={`${pct}% confidence`}>
      <span className="h-1.5 w-10 overflow-hidden rounded-full bg-surface">
        <span className={`block h-full ${tone}`} style={{ width: `${pct}%` }} />
      </span>
      <span className="text-[10px] text-slate-500">{pct}%</span>
    </span>
  );
}

// Score card with a bar fill.
export function ScoreCard({ name, value, confidence }: { name: string; value: number; confidence: number }) {
  const pct = Math.round(value * 100);
  const tone = value >= 0.75 ? "text-emerald-400" : value >= 0.5 ? "text-amber-400" : "text-red-400";
  return (
    <div className="rounded-xl border border-surface-border bg-surface p-3">
      <div className="flex items-baseline justify-between">
        <span className="text-xs uppercase tracking-wide text-slate-500">{name.replace(/_/g, " ")}</span>
        <span className={`text-lg font-semibold ${tone}`}>{pct}</span>
      </div>
      <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-surface-soft">
        <div className={`h-full ${value >= 0.75 ? "bg-emerald-500" : value >= 0.5 ? "bg-amber-500" : "bg-red-500"}`} style={{ width: `${pct}%` }} />
      </div>
      <div className="mt-1"><Confidence value={confidence} /></div>
    </div>
  );
}
