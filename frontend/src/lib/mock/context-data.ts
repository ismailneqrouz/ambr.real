// Mock data for the Context Engine surfaces (mocks mode).

import type { GroundedContext, MemoryRecord, SearchResult } from "@/lib/api/context-types";

export const mockMemories: MemoryRecord[] = [
  { id: "mem_1", kind: "semantic", content: "Jordan prefers async product demos over live calls", subject_type: "lead", subject_id: "lead_1", importance: 0.8, source: "session", score: 0.71 },
  { id: "mem_2", kind: "episodic", content: "Discovery call on Jul 14 went well — strong interest in coordination module", subject_type: "company", subject_id: "company_2", importance: 0.6, source: "ai", score: 0.44 },
  { id: "mem_3", kind: "entity", content: "Nimbus budget cycle closes end of Q3; procurement is slow", subject_type: "company", subject_id: "company_1", importance: 0.7, source: "manual", score: 0.38 },
];

export const mockSearchResults: SearchResult[] = [
  { source: "memory", id: "mem_1", kind: "semantic", title: "semantic", snippet: "Jordan prefers async product demos over live calls", score: 0.71 } as unknown as SearchResult,
  { source: "knowledge", id: "kb_1", title: "Logistics ICP Battlecard", snippet: "async demos win in logistics; target VP Ops", score: 0.52 },
  { source: "memory", id: "mem_3", title: "entity", snippet: "Nimbus budget cycle closes end of Q3", score: 0.31 },
];

export const mockGrounded: GroundedContext = {
  subject: { type: "lead", id: "lead_1", source: "inbound", status: "QUALIFIED", lead_score: 0.82, company_id: "company_1" },
  subject_type: "lead",
  subject_id: "lead_1",
  base: { config: { "ai.model": "gpt-4.1" }, enabled_features: ["ai_calls", "advanced_analytics"], permissions: ["can_view_leads"] },
  related: {
    company: [{ type: "company", id: "company_1", name: "Nimbus Logistics", industry: "Logistics", status: "ACTIVE" }],
    contact: [{ type: "contact", id: "contact_1", name: "Jordan Blake", title: "VP Operations", email: "jordan@nimbus.io" }],
    deal: [{ type: "deal", id: "deal_1", stage: "PROPOSAL", value: 96000 }],
  },
  graph: {
    nodes: [
      { type: "lead", id: "lead_1" },
      { type: "company", id: "company_1" },
      { type: "contact", id: "contact_1" },
      { type: "deal", id: "deal_1" },
    ],
    edges: [1, 2, 3],
  },
  timeline: [
    { event_type: "created", timestamp: "2026-07-01T09:00:00Z" },
    { event_type: "state_changed", timestamp: "2026-07-03T11:00:00Z", metadata: { from: "ENRICHED", to: "QUALIFIED" } },
  ],
  memories: [
    { id: "mem_1", content: "Jordan prefers async product demos over live calls", kind: "semantic", score: 0.71 },
  ],
  knowledge: [
    { id: "kb_1", title: "Logistics ICP Battlecard", summary: "async demos win in logistics; target VP Ops", score: 0.52 },
  ],
};
