"use client";

import { SectionNav } from "@/components/SectionNav";
import { StatusBadge } from "@/components/ui";

const TABS = [
  { label: "Execution Center", href: "/automation" },
  { label: "Executions", href: "/automation/executions" },
  { label: "Queues", href: "/automation/queues" },
  { label: "Automations", href: "/automation/automations" },
  { label: "Approvals", href: "/automation/approvals" },
  { label: "Metrics", href: "/automation/metrics" },
];

export function OpsNav() {
  return <SectionNav tabs={TABS} />;
}

// Kept for backwards-compatible imports; delegates to the shared StatusBadge.
export function ExecBadge({ state }: { state: string }) {
  return <StatusBadge status={state} />;
}
