"use client";

import { useEffect, useState } from "react";
import { aiApprovalsApi } from "@/lib/api/ai-services";
import type { Approval } from "@/lib/api/ai-types";
import { Card } from "@/components/ui";

export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    void aiApprovalsApi.pending().then(setApprovals);
  }, []);

  async function decide(id: string, grant: boolean) {
    setBusy(id);
    try {
      if (grant) await aiApprovalsApi.grant(id);
      else await aiApprovalsApi.reject(id);
      setApprovals((a) => a.filter((x) => x.id !== id));
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-4">
      <p className="text-xs text-slate-500">
        Some executions require human approval before dispatch — deleting CRM data, launching campaigns, sending email/LinkedIn, placing calls, or spending above threshold.
      </p>
      {approvals.length === 0 && (
        <div className="rounded-2xl border border-dashed border-surface-border p-10 text-center text-sm text-slate-500">
          No pending approvals.
        </div>
      )}
      {approvals.map((a) => (
        <Card key={a.id} title={a.action.replace(/_/g, " ")}>
          <div className="flex items-center justify-between">
            <div className="text-sm text-slate-400">
              <div>{a.reason}</div>
              <div className="text-xs text-slate-500">Execution {a.execution_id} · {new Date(a.created_at).toLocaleString()}</div>
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => decide(a.id, true)}
                disabled={busy === a.id}
                className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
              >
                Approve
              </button>
              <button
                onClick={() => decide(a.id, false)}
                disabled={busy === a.id}
                className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-1.5 text-xs text-red-300 hover:bg-red-500/20 disabled:opacity-50"
              >
                Reject
              </button>
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
}
