"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export interface SectionTab {
  label: string;
  href: string;
}

// One tab bar used by every section (Sales, AI Control, Execution OS,
// Intelligence). Replaces four near-identical per-section nav components — the
// Phase 25 consolidation. `exact` (default true for the first/root tab) avoids
// the root highlighting on child routes.
export function SectionNav({ tabs }: { tabs: SectionTab[] }) {
  const pathname = usePathname();
  return (
    <nav className="mb-6 flex flex-wrap gap-1 border-b border-surface-border">
      {tabs.map((tab) => {
        const active = pathname === tab.href;
        return (
          <Link
            key={tab.href}
            href={tab.href}
            className={`rounded-t-lg px-3 py-2 text-sm transition ${
              active ? "border-b-2 border-brand-500 text-white" : "text-slate-400 hover:text-slate-200"
            }`}
          >
            {tab.label}
          </Link>
        );
      })}
    </nav>
  );
}
