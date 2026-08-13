"use client";

import { useEffect, useState } from "react";
import { aiToolsApi } from "@/lib/api/ai-services";
import type { ToolDef } from "@/lib/api/ai-types";
import { DataTable, type Column } from "@/components/sales/DataTable";
import { StateBadge } from "@/components/ai/AiNav";

export default function ToolRegistryPage() {
  const [tools, setTools] = useState<ToolDef[]>([]);

  useEffect(() => {
    void aiToolsApi.list().then(setTools);
  }, []);

  const columns: Column<ToolDef>[] = [
    { key: "name", header: "Tool", render: (t) => <span className="font-medium text-white">{t.name}</span>, searchable: (t) => t.name },
    { key: "provider", header: "Provider", render: (t) => t.provider, searchable: (t) => t.provider },
    { key: "auth", header: "Auth", render: (t) => t.authentication },
    { key: "rate", header: "Rate/min", align: "right", render: (t) => t.rate_limit_per_minute },
    { key: "latency", header: "p95", align: "right", render: (t) => `${t.latency_ms_p95}ms` },
    { key: "cost", header: "Unit cost", align: "right", render: (t) => `$${t.unit_cost_usd.toFixed(3)}` },
    { key: "health", header: "Health", render: (t) => <StateBadge state={t.health} /> },
  ];

  return (
    <div className="space-y-4">
      <p className="text-xs text-slate-500">
        Tools register with the control plane; CrewAI never sees implementations — an agent requests a tool by id and AMBR validates and brokers it.
      </p>
      <DataTable rows={tools} columns={columns} rowKey={(t) => t.id} searchPlaceholder="Search tools…" />
    </div>
  );
}
