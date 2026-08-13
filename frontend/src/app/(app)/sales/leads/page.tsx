"use client";

import { useEffect, useState } from "react";
import { leadsApi } from "@/lib/api/domain-services";
import type { Lead } from "@/lib/api/domain-types";
import { DataTable, type Column } from "@/components/sales/DataTable";
import { TimelineView } from "@/components/sales/TimelineView";
import { Badge } from "@/components/ui";

const PRIORITY_TONE: Record<string, "default" | "warning" | "error"> = {
  low: "default",
  medium: "default",
  high: "warning",
  urgent: "error",
};

export default function LeadsPage() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [status, setStatus] = useState("");
  const [selected, setSelected] = useState<Lead | null>(null);

  useEffect(() => {
    void leadsApi.list().then(setLeads);
  }, []);

  const filtered = status ? leads.filter((l) => l.status === status) : leads;
  const statuses = Array.from(new Set(leads.map((l) => l.status)));

  const columns: Column<Lead>[] = [
    { key: "id", header: "Lead", render: (l) => <span className="font-mono text-xs text-white">{l.id.slice(0, 14)}</span>, searchable: (l) => l.id },
    { key: "company", header: "Company", render: (l) => l.company_id ?? "—", searchable: (l) => l.company_id ?? "" },
    { key: "source", header: "Source", render: (l) => l.source },
    { key: "status", header: "Status", render: (l) => <Badge>{l.status}</Badge> },
    { key: "priority", header: "Priority", render: (l) => <Badge tone={PRIORITY_TONE[l.priority]}>{l.priority}</Badge> },
    { key: "score", header: "Score", align: "right", render: (l) => l.lead_score.toFixed(2) },
  ];

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="lg:col-span-2">
        <DataTable
          rows={filtered}
          columns={columns}
          rowKey={(l) => l.id}
          onRowClick={setSelected}
          searchPlaceholder="Search leads…"
          filters={{ label: "Status", options: statuses, value: status, onChange: setStatus }}
        />
      </div>
      <div className="rounded-2xl border border-surface-border bg-surface-soft p-5">
        <h2 className="mb-4 text-sm font-semibold text-white">
          {selected ? "Lead timeline" : "Select a lead"}
        </h2>
        {selected ? (
          <>
            <div className="mb-4 space-y-1 text-sm">
              <div className="text-slate-300">Status: <Badge>{selected.status}</Badge></div>
              <div className="text-slate-500">Intent {selected.intent_score.toFixed(2)} · Fit {selected.fit_score.toFixed(2)} · Engagement {selected.engagement_score.toFixed(2)}</div>
            </div>
            <TimelineView entityType="lead" entityId={selected.id} />
          </>
        ) : (
          <p className="text-sm text-slate-500">Click a lead to view its timeline and intelligence scores.</p>
        )}
      </div>
    </div>
  );
}
