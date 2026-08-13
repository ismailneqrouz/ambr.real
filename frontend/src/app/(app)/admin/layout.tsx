import { SectionNav } from "@/components/SectionNav";

const TABS = [
  { label: "Overview", href: "/admin" },
  { label: "Observability", href: "/admin/observability" },
  { label: "Billing", href: "/admin/billing" },
  { label: "Secrets", href: "/admin/secrets" },
  { label: "Modules", href: "/admin/modules" },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <div>
      <SectionNav tabs={TABS} />
      {children}
    </div>
  );
}
