"use client";

import { useEffect, useState } from "react";
import { dealsApi } from "@/lib/api/domain-services";
import type { Deal } from "@/lib/api/domain-types";
import { DataTable, type Column } from "@/components/sales/DataTable";
import { Badge } from "@/components/ui";

const fmt = (n: number, c: string) => `${c === "USD" ? "$" : ""}${(n / 1000).toFixed(0)}k`;

export default function DealsPage() {
  const [deals, setDeals] = useState<Deal[]>([]);
  const [stage, setStage] = useState("");

  useEffect(() => {
    void dealsApi.list().then(setDeals);
  }, []);

  const filtered = stage ? deals.filter((d) => d.stage === stage) : deals;
  const stages = Array.from(new Set(deals.map((d) => d.stage)));

  const columns: Column<Deal>[] = [
    { key: "id", header: "Deal", render: (d) => <span className="font-mono text-xs text-white">{d.id.slice(0, 14)}</span>, searchable: (d) => d.id },
    { key: "company", header: "Company", render: (d) => d.company_id ?? "—", searchable: (d) => d.company_id ?? "" },
    { key: "stage", header: "Stage", render: (d) => <Badge tone={d.stage === "CLOSED_WON" ? "success" : "default"}>{d.stage}</Badge> },
    { key: "prob", header: "Probability", render: (d) => `${Math.round(d.probability * 100)}%` },
    { key: "close", header: "Close date", render: (d) => d.expected_close_date ?? "—" },
    { key: "value", header: "Value", align: "right", render: (d) => <span className="font-medium text-white">{fmt(d.value, d.currency)}</span> },
  ];

  return (
    <DataTable
      rows={filtered}
      columns={columns}
      rowKey={(d) => d.id}
      searchPlaceholder="Search deals…"
      filters={{ label: "Stage", options: stages, value: stage, onChange: setStage }}
    />
  );
}
