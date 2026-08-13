"use client";

import { useEffect, useState } from "react";
import { intelligenceApi } from "@/lib/api/intelligence-services";
import { mockSubjects } from "@/lib/mock/intelligence-data";
import type { CommitteeMember, UnifiedIntelligence } from "@/lib/api/intelligence-types";
import { Card, Badge } from "@/components/ui";
import { Confidence } from "@/components/intelligence/IntelNav";

const ROLE_TONE: Record<string, "success" | "warning" | "error" | "default"> = {
  champion: "success",
  economic_buyer: "success",
  decision_maker: "success",
  technical_buyer: "default",
  blocker: "error",
  influencer: "default",
};

// Buying committee (Part 6) — member cards with influence/authority, decision
// roles, and unknown-member gaps. Prepares the stakeholder-graph visualization.
export default function CommitteePage() {
  const [subject] = useState(mockSubjects[0]);
  const [u, setU] = useState<UnifiedIntelligence | null>(null);

  useEffect(() => {
    void intelligenceApi.unified(subject.type, subject.id).then(setU);
  }, [subject]);

  const committee = u?.buying_committee;

  return (
    <div className="space-y-6">
      {committee && (
        <div className="grid gap-4 sm:grid-cols-3">
          <Card title="Known members"><div className="text-2xl font-semibold text-white">{committee.members.filter((m) => m.known).length}</div></Card>
          <Card title="Unknown gaps"><div className="text-2xl font-semibold text-amber-400">{committee.unknown_members}</div></Card>
          <Card title="Avg influence"><div className="text-2xl font-semibold text-white">{committee.members.length ? Math.round((committee.members.reduce((s, m) => s + m.influence, 0) / committee.members.length) * 100) : 0}</div></Card>
        </div>
      )}

      <Card title="Committee members">
        <div className="grid gap-3 md:grid-cols-2">
          {committee?.members.map((m: CommitteeMember) => (
            <div key={m.contact_id} className={`rounded-xl border p-4 ${m.known ? "border-surface-border bg-surface" : "border-dashed border-amber-500/40 bg-surface"}`}>
              <div className="flex items-center justify-between">
                <div className="font-medium text-white">{m.name}</div>
                <Badge tone={ROLE_TONE[m.role] ?? "default"}>{m.role.replace(/_/g, " ")}</Badge>
              </div>
              <div className="mt-3 space-y-2 text-xs">
                <Meter label="Influence" value={m.influence} />
                <Meter label="Authority" value={m.authority} />
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Confidence</span>
                  <Confidence value={m.confidence} />
                </div>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

function Meter({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex items-center gap-2">
      <span className="w-16 text-slate-500">{label}</span>
      <div className="h-2 flex-1 overflow-hidden rounded bg-surface-soft">
        <div className="h-full bg-brand-600" style={{ width: `${value * 100}%` }} />
      </div>
      <span className="w-8 text-right text-slate-400">{Math.round(value * 100)}</span>
    </div>
  );
}
