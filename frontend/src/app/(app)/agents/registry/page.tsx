"use client";

import { useEffect, useState } from "react";
import { aiAgentsApi } from "@/lib/api/ai-services";
import type { AgentDef } from "@/lib/api/ai-types";
import { DataTable, type Column } from "@/components/sales/DataTable";
import { StateBadge } from "@/components/ai/AiNav";
import { Badge } from "@/components/ui";

export default function AgentRegistryPage() {
  const [agents, setAgents] = useState<AgentDef[]>([]);

  useEffect(() => {
    void aiAgentsApi.list().then(setAgents);
  }, []);

  const columns: Column<AgentDef>[] = [
    { key: "name", header: "Agent", render: (a) => <span className="font-medium text-white">{a.name}</span>, searchable: (a) => a.name },
    { key: "version", header: "Version", render: (a) => `v${a.version}` },
    { key: "workflow", header: "Workflow", render: (a) => <span className="font-mono text-xs">{a.workflow_name}</span> },
    { key: "tools", header: "Tools", render: (a) => a.allowed_tools.length },
    { key: "approval", header: "Approval", render: (a) => (a.requires_approval ? <Badge tone="warning">required</Badge> : <span className="text-slate-500">—</span>) },
    { key: "health", header: "Health", render: (a) => <StateBadge state={a.health} /> },
    { key: "status", header: "Status", render: (a) => <StateBadge state={a.status} /> },
  ];

  return (
    <div className="space-y-4">
      <p className="text-xs text-slate-500">
        Agents are <span className="text-slate-300">metadata</span>, never implementation — every external CrewAI agent registers itself here with its capabilities, required context, allowed tools, and limits.
      </p>
      <DataTable rows={agents} columns={columns} rowKey={(a) => a.id} searchPlaceholder="Search agents…" />
    </div>
  );
}
