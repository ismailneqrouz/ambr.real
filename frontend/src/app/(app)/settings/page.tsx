"use client";

import { useEffect, useState } from "react";
import { auditService, featureService, identityService } from "@/lib/api/services";
import { useAuth } from "@/lib/auth/context";
import type { AuditRecord, FeatureState, Role } from "@/lib/api/types";
import { Card, Badge } from "@/components/ui";

export default function SettingsPage() {
  const { me } = useAuth();
  const [features, setFeatures] = useState<FeatureState[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [audit, setAudit] = useState<AuditRecord[]>([]);

  useEffect(() => {
    void featureService.list().then(setFeatures);
    void identityService.roles().then(setRoles);
    void auditService.list().then(setAudit);
  }, []);

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Feature flags">
          <ul className="space-y-2">
            {features.map((f) => (
              <li key={f.feature} className="flex items-center justify-between text-sm">
                <span className="text-slate-300">{f.feature}</span>
                <Badge tone={f.enabled ? "success" : "default"}>
                  {f.enabled ? "enabled" : "disabled"}
                </Badge>
              </li>
            ))}
          </ul>
        </Card>

        <Card title="Roles">
          <ul className="space-y-2">
            {roles.map((r) => (
              <li key={r.id} className="text-sm">
                <div className="flex items-center gap-2">
                  <span className="font-medium text-white">{r.name}</span>
                  {r.is_system && <Badge>system</Badge>}
                </div>
                <div className="text-xs text-slate-500">{r.description}</div>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Card title="Your permissions">
        <div className="flex flex-wrap gap-2">
          {me?.permissions.map((p) => (
            <span key={p} className="rounded-lg bg-surface px-2 py-1 text-xs text-slate-300">
              {p}
            </span>
          ))}
        </div>
      </Card>

      <Card title="Recent audit trail">
        <div className="space-y-2 text-sm">
          {audit.map((a) => (
            <div key={a.id} className="flex items-center justify-between border-b border-surface-border pb-2">
              <div>
                <div className="text-slate-200">{a.action}</div>
                {a.reason && <div className="text-xs text-slate-500">{a.reason}</div>}
              </div>
              <div className="text-xs text-slate-500">{new Date(a.timestamp).toLocaleString()}</div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
