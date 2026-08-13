"use client";

import { useEffect, useState } from "react";
import { adminApi, type Invoice } from "@/lib/api/admin-services";
import { Card, MetricCard, ProgressBar } from "@/components/ui";

export default function BillingPage() {
  const [invoice, setInvoice] = useState<Invoice | null>(null);
  const [subscription, setSubscription] = useState<Awaited<ReturnType<typeof adminApi.subscription>> | null>(null);
  const [usage, setUsage] = useState<Awaited<ReturnType<typeof adminApi.usage>> | null>(null);

  useEffect(() => {
    void adminApi.invoice().then(setInvoice);
    void adminApi.subscription().then(setSubscription);
    void adminApi.usage().then(setUsage);
  }, []);

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-3">
        <MetricCard label="Plan" value={subscription?.plan ?? "—"} />
        <MetricCard label="Monthly base" value={subscription ? `$${subscription.price_usd}` : "—"} />
        <MetricCard label="This period" value={invoice ? `$${invoice.total_usd.toLocaleString()}` : "—"} delta={invoice?.period} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Usage vs. limits">
          <div className="space-y-3">
            {usage && Object.entries(usage).filter(([, u]) => u.limit != null).map(([meter, u]) => (
              <div key={meter}>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="text-slate-400">{meter.replace(/_/g, " ")}</span>
                  <span className="text-slate-500">{u.used.toLocaleString()} / {u.limit?.toLocaleString()}</span>
                </div>
                <ProgressBar value={u.utilization ?? 0} tone={(u.utilization ?? 0) > 0.85 ? "bg-red-500" : "bg-brand-600"} />
              </div>
            ))}
          </div>
        </Card>

        <Card title="Current invoice">
          <div className="space-y-2">
            {invoice?.line_items.map((li, i) => (
              <div key={i} className="flex items-center justify-between border-b border-surface-border pb-2 text-sm">
                <span className="text-slate-300">{li.description}</span>
                <span className="text-slate-200">${li.amount_usd.toLocaleString()}</span>
              </div>
            ))}
            <div className="flex items-center justify-between pt-1 text-sm font-semibold">
              <span className="text-white">Total</span>
              <span className="text-white">${invoice?.total_usd.toLocaleString()}</span>
            </div>
          </div>
          <p className="mt-3 text-xs text-slate-500">AMBR meters usage; Stripe integration handles payment. Metering is the source of truth.</p>
        </Card>
      </div>
    </div>
  );
}
