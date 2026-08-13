"use client";

import { useEffect, useState } from "react";
import { meetingsApi } from "@/lib/api/domain-services";
import type { Meeting } from "@/lib/api/domain-types";
import { Card, Badge } from "@/components/ui";

const TONE: Record<string, "default" | "success" | "warning"> = {
  SCHEDULED: "warning",
  COMPLETED: "success",
  STARTED: "default",
  CANCELLED: "default",
};

export default function MeetingsPage() {
  const [meetings, setMeetings] = useState<Meeting[]>([]);

  useEffect(() => {
    void meetingsApi.list().then(setMeetings);
  }, []);

  return (
    <div className="grid gap-4 md:grid-cols-2">
      {meetings.map((m) => (
        <Card key={m.id} title={m.title} action={<Badge tone={TONE[m.status] ?? "default"}>{m.status}</Badge>}>
          <div className="space-y-1 text-sm text-slate-400">
            <div>
              {m.scheduled_at ? new Date(m.scheduled_at).toLocaleString() : "Unscheduled"} · {m.duration_minutes} min
            </div>
            <div>{m.participants.length} participants</div>
            {m.notes && <p className="mt-2 text-xs text-slate-500">{m.notes}</p>}
          </div>
        </Card>
      ))}
      {meetings.length === 0 && <div className="text-sm text-slate-500">No meetings scheduled.</div>}
    </div>
  );
}
