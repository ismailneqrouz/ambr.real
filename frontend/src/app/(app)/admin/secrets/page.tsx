"use client";

import { useEffect, useState } from "react";
import { adminApi, type SecretMeta } from "@/lib/api/admin-services";
import { Card, Badge, EmptyState } from "@/components/ui";

// Secrets — metadata only. Plaintext is never sent to the browser: the API
// returns a redacted last-4 hint, and only trusted server-side callers decrypt.
export default function SecretsPage() {
  const [secrets, setSecrets] = useState<SecretMeta[]>([]);

  useEffect(() => {
    void adminApi.secrets().then(setSecrets);
  }, []);

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
        🔒 Secret values are encrypted at rest and never returned to the frontend. This view shows metadata and a last-4 hint only.
      </div>
      <Card title="Workspace & organization secrets">
        {secrets.length === 0 ? (
          <EmptyState title="No secrets configured" note="Add provider keys to enable integrations." />
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="pb-2">Name</th>
                <th className="pb-2">Provider</th>
                <th className="pb-2">Scope</th>
                <th className="pb-2">Value</th>
                <th className="pb-2">Added</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-border">
              {secrets.map((s) => (
                <tr key={s.id} className="text-slate-300">
                  <td className="py-3 font-medium text-white">{s.name}</td>
                  <td className="py-3">{s.provider}</td>
                  <td className="py-3"><Badge>{s.scope}</Badge></td>
                  <td className="py-3 font-mono text-slate-500">{s.hint}</td>
                  <td className="py-3 text-xs text-slate-500">{new Date(s.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}
