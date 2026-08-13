"use client";

import { useEffect, useState } from "react";
import { companiesApi } from "@/lib/api/domain-services";
import type { Company } from "@/lib/api/domain-types";
import { DataTable, type Column } from "@/components/sales/DataTable";
import { Badge } from "@/components/ui";

export default function CompaniesPage() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [industry, setIndustry] = useState("");

  useEffect(() => {
    void companiesApi.list().then(setCompanies);
  }, []);

  const filtered = industry ? companies.filter((c) => c.industry === industry) : companies;
  const industries = Array.from(new Set(companies.map((c) => c.industry).filter(Boolean)));

  const columns: Column<Company>[] = [
    { key: "name", header: "Company", render: (c) => <span className="font-medium text-white">{c.name}</span>, searchable: (c) => c.name },
    { key: "domain", header: "Domain", render: (c) => c.domain, searchable: (c) => c.domain },
    { key: "industry", header: "Industry", render: (c) => c.industry },
    { key: "size", header: "Size", render: (c) => c.size },
    { key: "location", header: "Location", render: (c) => c.location },
    { key: "status", header: "Status", render: (c) => <Badge tone={c.status === "ACTIVE" ? "success" : "default"}>{c.status}</Badge> },
  ];

  return (
    <DataTable
      rows={filtered}
      columns={columns}
      rowKey={(c) => c.id}
      searchPlaceholder="Search companies…"
      filters={{ label: "Industry", options: industries, value: industry, onChange: setIndustry }}
    />
  );
}
