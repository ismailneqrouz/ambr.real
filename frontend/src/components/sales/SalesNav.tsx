"use client";

import { SectionNav } from "@/components/SectionNav";

const SALES_TABS = [
  { label: "Dashboard", href: "/sales" },
  { label: "Leads", href: "/sales/leads" },
  { label: "Companies", href: "/sales/companies" },
  { label: "Contacts", href: "/sales/contacts" },
  { label: "Deals", href: "/sales/deals" },
  { label: "Pipeline", href: "/sales/pipeline" },
  { label: "Meetings", href: "/sales/meetings" },
  { label: "Campaigns", href: "/sales/campaigns" },
];

export function SalesNav() {
  return <SectionNav tabs={SALES_TABS} />;
}
