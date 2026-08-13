"use client";

import { useEffect, useState } from "react";
import { researchApi } from "@/lib/api/intelligence-services";
import type { ResearchRequest } from "@/lib/api/intelligence-types";
import { Card, Badge } from "@/components/ui";

// Research status (Part 16) — the coordinator between AMBR and external CrewAI
// research agents. AMBR queues, tracks, receives, validates, merges, and versions.
export default function ResearchPage() {
  const [requests, setRequests] = useState<ResearchRequest[]>([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    void researchApi.list().then(setRequests);
  }, []);

  async function queue() {
    setBusy(true);
    try {
      const req = await researchApi.request("lead", "lead_1", "deep_dive");
      setRequests((r) => [req, ...r]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="max-w-2xl text-xs text-slate-500">
          The orchestrator does not perform research — CrewAI does. It coordinates: queue a request, hand the agent the current context, receive validated results, and merge them into versioned intelligence.
        </p>
        <button onClick={queue} disabled={busy} className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-500 disabled:opacity-50">
          {busy ? "Queuing…" : "Queue research"}
        </button>
      </div>

      <Card title="Research requests">
        <table className="w-full text-left text-sm">
          <thead className="text-xs uppercase tracking-wide text-slate-500">
            <tr>
              <th className="pb-2">Type</th>
              <th className="pb-2">Subject</th>
              <th className="pb-2">Execution</th>
              <th className="pb-2">Merged facets</th>
              <th className="pb-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-surface-border">
            {requests.map((r) => (
              <tr key={r.id} className="text-slate-300">
                <td className="py-3 text-white">{r.research_type.replace(/_/g, " ")}</td>
                <td className="py-3">{r.subject_type} {r.subject_id}</td>
                <td className="py-3 font-mono text-xs">{r.execution_id ?? "—"}</td>
                <td className="py-3">
                  <div className="flex flex-wrap gap-1">
                    {r.merged_facets.length ? r.merged_facets.map((f) => <Badge key={f}>{f}</Badge>) : <span className="text-slate-600">—</span>}
                  </div>
                </td>
                <td className="py-3">
                  <Badge tone={r.status === "completed" ? "success" : r.status === "running" ? "warning" : "default"}>{r.status}</Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
