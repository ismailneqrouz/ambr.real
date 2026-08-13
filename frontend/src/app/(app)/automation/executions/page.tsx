"use client";

import { useEffect, useState } from "react";
import { opsExecutionsApi } from "@/lib/api/operations-services";
import type { ExecutionSummary, HistoryEntry } from "@/lib/api/operations-types";
import { DataTable, type Column } from "@/components/sales/DataTable";
import { ExecBadge } from "@/components/operations/OpsNav";

// Executions list + inspector (history/timeline). Part 22: Executions,
// Execution Inspector, Execution Timeline, Execution History.
export default function ExecutionsPage() {
  const [rows, setRows] = useState<ExecutionSummary[]>([]);
  const [status, setStatus] = useState("");
  const [selected, setSelected] = useState<ExecutionSummary | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>([]);

  useEffect(() => {
    void opsExecutionsApi.list().then(setRows);
  }, []);

  useEffect(() => {
    if (selected) void opsExecutionsApi.history(selected.id).then(setHistory);
    else setHistory([]);
  }, [selected]);

  const filtered = status ? rows.filter((r) => r.status === status) : rows;
  const statuses = Array.from(new Set(rows.map((r) => r.status)));

  async function act(id: string, action: "cancel" | "retry" | "pause" | "resume") {
    const updated = await opsExecutionsApi.action(id, action);
    setRows((rs) => rs.map((r) => (r.id === id ? updated : r)));
    setSelected(updated);
  }

  const columns: Column<ExecutionSummary>[] = [
    { key: "type", header: "Type", render: (e) => <span className="text-white">{e.execution_type}</span>, searchable: (e) => e.execution_type },
    { key: "queue", header: "Queue", render: (e) => e.queue },
    { key: "trigger", header: "Trigger", render: (e) => e.trigger },
    { key: "status", header: "Status", render: (e) => <ExecBadge state={e.status} /> },
    { key: "deps", header: "Deps", render: (e) => e.depends_on.length || "—" },
    { key: "cost", header: "Cost", align: "right", render: (e) => (e.execution_cost_usd ? `$${e.execution_cost_usd.toFixed(3)}` : "—") },
  ];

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
        <h2 className="mb-4 text-sm font-semibold text-white">{selected ? "Execution inspector" : "Select an execution"}</h2>
        {selected ? (
          <div className="space-y-3 text-sm">
            <Row label="ID" value={selected.id} mono />
            <Row label="Type" value={selected.execution_type} />
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Status</span>
              <ExecBadge state={selected.status} />
            </div>
            {selected.entity_type && <Row label="Entity" value={`${selected.entity_type} ${selected.entity_id ?? ""}`} />}
            {selected.ai_execution_id && <Row label="AI execution" value={selected.ai_execution_id} mono />}
            {selected.workflow_reference && <Row label="Workflow" value={selected.workflow_reference} mono />}
            <Row label="Retries" value={String(selected.retry_count)} />
            <Row label="Version" value={String(selected.version)} />

            {["RUNNING", "QUEUED", "BLOCKED", "WAITING_APPROVAL"].includes(selected.status) && (
              <div className="flex gap-2 pt-1">
                <button onClick={() => act(selected.id, "cancel")} className="flex-1 rounded-lg border border-red-500/40 bg-red-500/10 py-1.5 text-xs text-red-300 hover:bg-red-500/20">Cancel</button>
              </div>
            )}
            {selected.status === "FAILED" && (
              <button onClick={() => act(selected.id, "retry")} className="w-full rounded-lg bg-brand-600 py-1.5 text-xs font-medium text-white hover:bg-brand-500">Retry</button>
            )}

            <div className="pt-3">
              <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Timeline</div>
              <ol className="relative border-l border-surface-border pl-4">
                {history.map((h) => (
                  <li key={h.id} className="mb-3 last:mb-0">
                    <span className="absolute -left-[5px] h-2 w-2 rounded-full bg-brand-600" />
                    <div className="text-xs text-slate-200">
                      {h.kind.replace(/_/g, " ")}
                      {typeof h.data.from === "string" && typeof h.data.to === "string" && (
                        <span className="text-slate-500"> — {String(h.data.from)} → {String(h.data.to)}</span>
                      )}
                    </div>
                    <div className="text-[10px] text-slate-600">{new Date(h.timestamp).toLocaleString()} · {h.actor ?? "system"}</div>
                  </li>
                ))}
                {history.length === 0 && <li className="text-xs text-slate-600">No history.</li>}
              </ol>
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-500">Click an execution to inspect its lifecycle, references, and full history.</p>
        )}
      </div>
    </div>
  );
}

function Row({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="flex items-center justify-between gap-2">
      <span className="text-slate-500">{label}</span>
      <span className={mono ? "truncate font-mono text-xs text-slate-300" : "text-slate-200"}>{value}</span>
    </div>
  );
}
