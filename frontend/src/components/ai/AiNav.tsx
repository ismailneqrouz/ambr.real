"use client";

import { SectionNav } from "@/components/SectionNav";
import { StatusBadge } from "@/components/ui";

const TABS = [
  { label: "Control Center", href: "/agents" },
  { label: "Executions", href: "/agents/executions" },
  { label: "Agent Registry", href: "/agents/registry" },
  { label: "Tool Registry", href: "/agents/tools" },
  { label: "Cost", href: "/agents/cost" },
  { label: "Health", href: "/agents/health" },
  { label: "Approvals", href: "/agents/approvals" },
  { label: "Live Activity", href: "/agents/activity" },
];

export function AiNav() {
  return <SectionNav tabs={TABS} />;
}

// Kept for backwards-compatible imports; delegates to the shared StatusBadge.
export function StateBadge({ state }: { state: string }) {
  return <StatusBadge status={state} />;
}
