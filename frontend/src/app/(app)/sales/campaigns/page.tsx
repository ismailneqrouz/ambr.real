"use client";

import { useEffect, useState } from "react";
import { campaignsApi } from "@/lib/api/domain-services";
import type { Campaign } from "@/lib/api/domain-types";
import { Card, Badge } from "@/components/ui";

const TONE: Record<string, "default" | "success" | "warning"> = {
  RUNNING: "success",
  DRAFT: "default",
  READY: "warning",
  PAUSED: "warning",
  COMPLETED: "default",
};

export default function CampaignsPage() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);

  useEffect(() => {
    void campaignsApi.list().then(setCampaigns);
  }, []);

  return (
    <div className="grid gap-4 md:grid-cols-2">
      {campaigns.map((c) => {
        const m = c.metrics as { sent?: number; opened?: number; replied?: number };
        return (
          <Card key={c.id} title={c.name} action={<Badge tone={TONE[c.status] ?? "default"}>{c.status}</Badge>}>
            <div className="space-y-2 text-sm text-slate-400">
              <div className="flex gap-2">
                <Badge>{c.type}</Badge>
                {c.channels.map((ch) => (
                  <Badge key={ch}>{ch}</Badge>
                ))}
              </div>
              <div>{c.lead_ids.length} leads targeted</div>
              {m.sent != null && (
                <div className="mt-2 grid grid-cols-3 gap-2 text-center">
                  <Metric label="Sent" value={m.sent} />
                  <Metric label="Opened" value={m.opened ?? 0} />
                  <Metric label="Replied" value={m.replied ?? 0} />
                </div>
              )}
            </div>
          </Card>
        );
      })}
      {campaigns.length === 0 && <div className="text-sm text-slate-500">No campaigns yet.</div>}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg bg-surface p-2">
      <div className="text-base font-semibold text-white">{value}</div>
      <div className="text-[10px] uppercase tracking-wide text-slate-500">{label}</div>
    </div>
  );
}
