"use client";

import { useEffect, useState } from "react";
import { opsApprovalsApi } from "@/lib/api/operations-services";
import type { Approval } from "@/lib/api/operations-types";
import { Card, Badge } from "@/components/ui";

// Pending approvals (Part 11) — multi-step approvals with per-step state.
export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    void opsApprovalsApi.pending().then(setApprovals);
  }, []);

  async function decide(id: string, grant: boolean) {
    setBusy(id);
    try {
      if (grant) await opsApprovalsApi.approve(id);
      else await opsApprovalsApi.reject(id);
      setApprovals((a) => a.filter((x) => x.id !== id));
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-4">
      <p className="text-xs text-slate-500">
        Executions can pause for single or multi-step human approval — with role steps, escalation, and a decision history. Approving the final step resumes the execution automatically.
      </p>
      {approvals.length === 0 && (
        <div className="rounded-2xl border border-dashed border-surface-border p-10 text-center text-sm text-slate-500">No pending approvals.</div>
      )}
      {approvals.map((a) => (
        <Card key={a.id} title={a.action.replace(/[._]/g, " ")}>
          <div className="flex items-start justify-between">
            <div>
              <div className="text-xs text-slate-500">Execution {a.execution_id}</div>
              <div className="mt-2 flex flex-wrap items-center gap-1.5">
                {a.steps.map((s, i) => (
                  <span key={i} className="flex items-center gap-1.5">
                    {i > 0 && <span className="text-slate-600">→</span>}
                    <span className={`rounded-lg px-2 py-0.5 text-xs ${i === a.current_step ? "bg-brand-600/20 text-brand-400" : "bg-surface text-slate-400"}`}>
                      {s.name}{s.required_role ? ` (${s.required_role})` : ""}
                    </span>
                  </span>
                ))}
              </div>
            </div>
            <div className="flex gap-2">
              <button onClick={() => decide(a.id, true)} disabled={busy === a.id} className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50">Approve</button>
              <button onClick={() => decide(a.id, false)} disabled={busy === a.id} className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-1.5 text-xs text-red-300 hover:bg-red-500/20 disabled:opacity-50">Reject</button>
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
}
