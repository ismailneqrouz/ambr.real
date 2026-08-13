"use client";

import { useEffect, useState } from "react";
import { knowledgeSearchApi } from "@/lib/api/context-services";
import { Card, PlaceholderPanel } from "@/components/ui";

const DOCS = [
  { name: "ICP & Segmentation.pdf", size: "1.2 MB", updated: "2026-07-10" },
  { name: "Competitive Battlecards.docx", size: "480 KB", updated: "2026-07-14" },
  { name: "Q3 Pricing Guide.xlsx", size: "96 KB", updated: "2026-07-15" },
];

export default function KnowledgePage() {
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<Array<{ id: string; title: string; summary: string; score: number }>>([]);

  useEffect(() => {
    void knowledgeSearchApi.search("").then(setHits);
  }, []);

  async function search(e: React.FormEvent) {
    e.preventDefault();
    setHits(await knowledgeSearchApi.search(query));
  }

  return (
    <div className="space-y-6">
      <Card title="Semantic knowledge search">
        <form onSubmit={search} className="mb-4 flex gap-2">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search the knowledge base by meaning…"
            className="flex-1 rounded-lg border border-surface-border bg-surface px-3 py-2 text-sm text-white outline-none focus:border-brand-500"
          />
          <button className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-500">Search</button>
        </form>
        <div className="space-y-2">
          {hits.map((h) => (
            <div key={h.id} className="flex items-start justify-between border-b border-surface-border pb-2">
              <div>
                <div className="text-sm text-slate-200">{h.title}</div>
                <div className="text-xs text-slate-500">{h.summary}</div>
              </div>
              <span className="text-xs text-slate-500">{h.score.toFixed(2)}</span>
            </div>
          ))}
          {hits.length === 0 && <div className="text-sm text-slate-500">No matches.</div>}
        </div>
      </Card>

      <Card title="Documents" action={<span className="text-xs text-slate-500">Retrieval-ready</span>}>
        <table className="w-full text-left text-sm">
          <thead className="text-xs uppercase tracking-wide text-slate-500">
            <tr>
              <th className="pb-2">Document</th>
              <th className="pb-2">Size</th>
              <th className="pb-2">Updated</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-surface-border">
            {DOCS.map((d) => (
              <tr key={d.name} className="text-slate-300">
                <td className="py-3 text-white">{d.name}</td>
                <td className="py-3">{d.size}</td>
                <td className="py-3 text-slate-500">{d.updated}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <PlaceholderPanel
        title="Documents are embedded and searched by meaning"
        note="Knowledge documents are indexed into the tenant/workspace vector namespace; search ranks by embedding similarity. Bodies live behind Object Storage — indexing chunked body text lands when storage retrieval is wired."
      />
    </div>
  );
}
