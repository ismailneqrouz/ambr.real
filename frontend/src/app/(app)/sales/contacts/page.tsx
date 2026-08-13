"use client";

import { useEffect, useState } from "react";
import { contactsApi } from "@/lib/api/domain-services";
import type { Contact } from "@/lib/api/domain-types";
import { DataTable, type Column } from "@/components/sales/DataTable";
import { Badge } from "@/components/ui";

export default function ContactsPage() {
  const [contacts, setContacts] = useState<Contact[]>([]);

  useEffect(() => {
    void contactsApi.list().then(setContacts);
  }, []);

  const columns: Column<Contact>[] = [
    { key: "name", header: "Name", render: (c) => <span className="font-medium text-white">{c.name}</span>, searchable: (c) => c.name },
    { key: "title", header: "Title", render: (c) => c.title, searchable: (c) => c.title },
    { key: "email", header: "Email", render: (c) => c.email, searchable: (c) => c.email },
    { key: "department", header: "Dept", render: (c) => c.department },
    { key: "power", header: "Decision power", render: (c) => <Badge tone={c.decision_power === "decision_maker" ? "success" : "default"}>{c.decision_power}</Badge> },
    { key: "status", header: "Status", render: (c) => <Badge>{c.status}</Badge> },
  ];

  return (
    <DataTable rows={contacts} columns={columns} rowKey={(c) => c.id} searchPlaceholder="Search contacts…" />
  );
}
