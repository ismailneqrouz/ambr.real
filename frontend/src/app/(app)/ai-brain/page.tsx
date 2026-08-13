"use client";

import { useEffect, useState } from "react";
import { contextApi } from "@/lib/api/context-services";
import { leadsApi } from "@/lib/api/domain-services";
import type { GroundedContext, SearchResult } from "@/lib/api/context-types";
import type { Lead } from "@/lib/api/domain-types";
import { Card, Badge, PlaceholderPanel } from "@/components/ui";

// The AI Brain surface = the Context Foundation made visible: unified semantic
// search + the entity-grounded context AMBR assembles for an AI execution.
export default function AiBrainPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedLead, setSelectedLead] = useState<string | null>(null);
  const [grounded, setGrounded] = useState<GroundedContext | null>(null);

  useEffect(() => {
    void leadsApi.list().then((ls) => {
      setLeads(ls);
      if (ls[0]) setSelectedLead(ls[0].id);
    });
    void contextApi.search("").then(setResults);
  }, []);

  useEffect(() => {
    if (selectedLead) void contextApi.grounded("lead", selectedLead).then(setGrounded);
  }, [selectedLead]);

  async function runSearch(e: React.FormEvent) {
    e.preventDefault();
    setResults(await contextApi.search(query));
  }

  return (
    <div className="space-y-6">
      <Card title="Semantic search — memory + knowledge">
        <form onSubmit={runSearch} className="mb-4 flex gap-2">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search everything AMBR knows…"
            className="flex-1 rounded-lg border border-surface-border bg-surface px-3 py-2 text-sm text-white outline-none focus:border-brand-500"
          />
          <button className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-500">Search</button>
        </form>
        <div className="space-y-2">
          {results.map((r) => (
            <div key={`${r.source}-${r.id}`} className="flex items-start justify-between border-b border-surface-border pb-2">
              <div>
                <div className="flex items-center gap-2">
                  <Badge tone={r.source === "memory" ? "success" : "default"}>{r.source}</Badge>
                  <span className="text-sm text-slate-200">{r.title}</span>
                </div>
                <div className="text-xs text-slate-500">{r.snippet}</div>
              </div>
              <span className="text-xs text-slate-500">{r.score.toFixed(2)}</span>
            </div>
          ))}
          {results.length === 0 && <div className="text-sm text-slate-500">No matches.</div>}
        </div>
      </Card>

      <Card
        title="Grounded context (what an agent receives)"
        action={
          <select
            value={selectedLead ?? ""}
            onChange={(e) => setSelectedLead(e.target.value)}
            className="rounded-lg border border-surface-border bg-surface px-2 py-1 text-xs text-slate-200"
          >
            {leads.map((l) => (
              <option key={l.id} value={l.id}>{l.id.slice(0, 14)}</option>
            ))}
          </select>
        }
      >
        {grounded ? (
          <div className="grid gap-4 lg:grid-cols-2">
            <Section title="Subject">
              <pre className="overflow-x-auto rounded-lg bg-surface p-3 text-xs text-slate-300">{JSON.stringify(grounded.subject, null, 2)}</pre>
            </Section>
            <Section title={`Business graph (${grounded.graph.nodes.length} nodes)`}>
              <div className="flex flex-wrap gap-2">
                {grounded.graph.nodes.map((n) => (
                  <Badge key={`${n.type}-${n.id}`}>{n.type}</Badge>
                ))}
              </div>
            </Section>
            <Section title={`Relevant memories (${grounded.memories.length})`}>
              <ul className="space-y-1 text-xs text-slate-400">
                {grounded.memories.map((m) => (
                  <li key={m.id}>• {m.content} <span className="text-slate-600">({m.score.toFixed(2)})</span></li>
                ))}
                {grounded.memories.length === 0 && <li className="text-slate-600">none</li>}
              </ul>
            </Section>
            <Section title={`Relevant knowledge (${grounded.knowledge.length})`}>
              <ul className="space-y-1 text-xs text-slate-400">
                {grounded.knowledge.map((k) => (
                  <li key={k.id}>• {k.title} <span className="text-slate-600">({k.score.toFixed(2)})</span></li>
                ))}
                {grounded.knowledge.length === 0 && <li className="text-slate-600">none</li>}
              </ul>
            </Section>
          </div>
        ) : (
          <div className="text-sm text-slate-500">Select a lead to assemble its grounded context.</div>
        )}
      </Card>

      <PlaceholderPanel
        title="This context is firewalled before it reaches CrewAI"
        note="The AI Control Plane's Context Firewall keeps only the keys an agent declared it needs and redacts PII before the grounded context enters the AI Execution Package."
      />
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">{title}</div>
      {children}
    </div>
  );
}
