"use client";

import { useEffect, useState } from "react";
import { memoryApi } from "@/lib/api/context-services";
import type { MemoryRecord } from "@/lib/api/context-types";
import { Card, Badge, PlaceholderPanel } from "@/components/ui";

const KIND_TONE: Record<string, "default" | "success" | "warning"> = {
  semantic: "success",
  episodic: "default",
  entity: "warning",
};

// Semantic (long-term) memory: recall by relevance, remember new facts. Distinct
// from a session's temporary working memory, which is discarded on close.
export default function MemoryPage() {
  const [query, setQuery] = useState("");
  const [memories, setMemories] = useState<MemoryRecord[]>([]);
  const [draft, setDraft] = useState("");

  useEffect(() => {
    void memoryApi.recall("").then(setMemories);
  }, []);

  async function recall(e: React.FormEvent) {
    e.preventDefault();
    setMemories(await memoryApi.recall(query));
  }

  async function remember(e: React.FormEvent) {
    e.preventDefault();
    if (!draft.trim()) return;
    const created = await memoryApi.remember(draft.trim());
    setMemories((m) => [created, ...m]);
    setDraft("");
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-4">
          <Card title="Recall">
            <form onSubmit={recall} className="mb-4 flex gap-2">
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="What do we know about…"
                className="flex-1 rounded-lg border border-surface-border bg-surface px-3 py-2 text-sm text-white outline-none focus:border-brand-500"
              />
              <button className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-500">Recall</button>
            </form>
            <div className="space-y-2">
              {memories.map((m) => (
                <div key={m.id} className="flex items-start justify-between border-b border-surface-border pb-2">
                  <div>
                    <div className="text-sm text-slate-200">{m.content}</div>
                    <div className="mt-1 flex items-center gap-2 text-xs text-slate-500">
                      <Badge tone={KIND_TONE[m.kind] ?? "default"}>{m.kind}</Badge>
                      <span>{m.source}</span>
                      {m.subject_type && <span>· about {m.subject_type}</span>}
                    </div>
                  </div>
                  {m.score != null && <span className="text-xs text-slate-500">{m.score.toFixed(2)}</span>}
                </div>
              ))}
              {memories.length === 0 && <div className="text-sm text-slate-500">No memories yet.</div>}
            </div>
          </Card>
        </div>

        <Card title="Remember">
          <form onSubmit={remember} className="space-y-3">
            <textarea
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder="Capture a durable fact (e.g. 'prefers async demos')…"
              rows={4}
              className="w-full rounded-lg border border-surface-border bg-surface px-3 py-2 text-sm text-white outline-none focus:border-brand-500"
            />
            <button className="w-full rounded-lg bg-brand-600 py-2 text-sm font-medium text-white hover:bg-brand-500">Store memory</button>
          </form>
        </Card>
      </div>

      <PlaceholderPanel
        title="Long-term memory is embedded and recalled by relevance"
        note="Memories are vectorized (a local lexical embedder now; a real embedding model plugs in via the same interface as a registered Tool) and stored per tenant/workspace — recall never crosses a boundary. Promotion from a session's temporary context is always explicit and audited."
      />
    </div>
  );
}
