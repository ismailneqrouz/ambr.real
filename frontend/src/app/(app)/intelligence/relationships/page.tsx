"use client";

import { useEffect, useState } from "react";
import { intelligenceApi } from "@/lib/api/intelligence-services";
import { mockSubjects } from "@/lib/mock/intelligence-data";
import type { UnifiedIntelligence } from "@/lib/api/intelligence-types";
import { Card, Badge, PlaceholderPanel } from "@/components/ui";

const TYPE_TONE: Record<string, string> = {
  company: "bg-brand-600/20 text-brand-400",
  contact: "bg-emerald-500/15 text-emerald-400",
  deal: "bg-amber-500/15 text-amber-400",
  lead: "bg-sky-500/15 text-sky-400",
};

// Relationship graph (Part 3) — a radial node view around the subject. Prepares
// for a full graph visualization (Neo4j-backed) later.
export default function RelationshipsPage() {
  const [subject] = useState(mockSubjects[0]);
  const [u, setU] = useState<UnifiedIntelligence | null>(null);

  useEffect(() => {
    void intelligenceApi.unified(subject.type, subject.id).then(setU);
  }, [subject]);

  const nodes = u?.relationships ?? [];

  return (
    <div className="space-y-6">
      <Card title="Relationship graph">
        <div className="relative flex min-h-[280px] items-center justify-center">
          {/* Center node */}
          <div className="absolute z-10 rounded-full bg-brand-600 px-4 py-3 text-sm font-semibold text-white shadow-lg">
            {subject.type} · {subject.id}
          </div>
          {/* Neighbors arranged radially */}
          {nodes.map((n, i) => {
            const angle = (i / Math.max(1, nodes.length)) * 2 * Math.PI;
            const x = Math.cos(angle) * 120;
            const y = Math.sin(angle) * 100;
            return (
              <div
                key={`${n.type}-${n.id}-${i}`}
                className={`absolute rounded-lg px-3 py-1.5 text-xs ${TYPE_TONE[n.type] ?? "bg-slate-500/15 text-slate-300"}`}
                style={{ transform: `translate(${x}px, ${y}px)` }}
              >
                {n.type} {n.id}
              </div>
            );
          })}
        </div>
      </Card>

      <div className="flex flex-wrap gap-2">
        {nodes.map((n, i) => (
          <Badge key={i}>{n.type}: {n.id}</Badge>
        ))}
      </div>

      <PlaceholderPanel
        title="Network discovery mines your existing CRM for warm paths"
        note="When a target company enters, AMBR searches existing contacts, leads, deals, industry peers, and the relationship graph — and stores every discovered connection. Rich links (employee moved, shared investor, former colleague) are added when an enrichment signal or CrewAI research supplies the evidence. Backed by the Neo4j-ready relationship engine."
      />
    </div>
  );
}
