"use client";

import { useEffect, useState } from "react";
import { aiExecutionsApi } from "@/lib/api/ai-services";
import type { ExecutionSummary } from "@/lib/api/ai-types";
import { DataTable, type Column } from "@/components/sales/DataTable";
import { StateBadge } from "@/components/ai/AiNav";

export default function ExecutionsPage() {
  const [rows, setRows] = useState<ExecutionSummary[]>([]);
  const [status, setStatus] = useState("");
  const [selected, setSelected] = useState<ExecutionSummary | null>(null);

  useEffect(() => {
    void aiExecutionsApi.list().then(setRows);
  }, []);

  const filtered = status ? rows.filter((r) => r.status === status) : rows;
  const statuses = Array.from(new Set(rows.map((r) => r.status)));

  const columns: Column<ExecutionSummary>[] = [
    { key: "id", header: "Execution", render: (e) => <span className="font-mono text-xs text-white">{e.id}</span>, searchable: (e) => e.id },
    { key: "agent", header: "Agent", render: (e) => e.agent_name, searchable: (e) => e.agent_name },
    { key: "status", header: "Status", render: (e) => <StateBadge state={e.status} /> },
    { key: "tokens", header: "Tokens", align: "right", render: (e) => e.tokens },
    { key: "cost", header: "Cost", align: "right", render: (e) => `$${e.cost_usd.toFixed(3)}` },
    { key: "conf", header: "Confidence", align: "right", render: (e) => e.confidence.toFixed(2) },
  ];

  async function cancel(id: string) {
    const updated = await aiExecutionsApi.cancel(id);
    setRows((rs) => rs.map((r) => (r.id === id ? updated : r)));
    setSelected(updated);
  }

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="lg:col-span-2">
        <DataTable
          rows={filtered}
          columns={columns}
          rowKey={(e) => e.id}
          onRowClick={setSelected}
          searchPlaceholder="Search executions…"
          filters={{ label: "Status", options: statuses, value: status, onChange: setStatus }}
        />
      </div>
      <div className="rounded-2xl border border-surface-border bg-surface-soft p-5">
        <h2 className="mb-4 text-sm font-semibold text-white">{selected ? "Execution detail" : "Select an execution"}</h2>
        {selected ? (
          <div className="space-y-3 text-sm">
            <Row label="ID" value={selected.id} mono />
            <Row label="Agent" value={selected.agent_name} />
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Status</span>
              <StateBadge state={selected.status} />
            </div>
            <Row label="Workflow" value={selected.workflow_id ?? "—"} mono />
            <Row label="Priority" value={String(selected.priority)} />
            <Row label="Retries" value={String(selected.retries)} />
            <Row label="Duration" value={`${selected.duration_ms} ms`} />
            <Row label="Tokens" value={String(selected.tokens)} />
            <Row label="Cost" value={`$${selected.cost_usd.toFixed(4)}`} />
            <Row label="Confidence" value={selected.confidence.toFixed(2)} />
            {["RUNNING", "QUEUED", "WAITING"].includes(selected.status) && (
              <button
                onClick={() => cancel(selected.id)}
                className="mt-2 w-full rounded-lg border border-red-500/40 bg-red-500/10 py-2 text-sm text-red-300 hover:bg-red-500/20"
              >
                Cancel execution
              </button>
            )}
          </div>
        ) : (
          <p className="text-sm text-slate-500">Click an execution to inspect its workflow, cost, and quality.</p>
        )}
      </div>
    </div>
  );
}

function Row({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-slate-500">{label}</span>
      <span className={mono ? "font-mono text-xs text-slate-300" : "text-slate-200"}>{value}</span>
    </div>
  );
}
