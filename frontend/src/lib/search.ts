// Unified fuzzy search (Part 13). A dependency-free subsequence matcher over a
// client-side index of navigation, commands, and entities. Semantic search
// (Phase 3 `/context/search`) plugs in here later for meaning-based results; this
// is the fast, offline, keystroke-latency layer.

import { NAV_ITEMS } from "@/components/navigation";
import { mockAgents } from "@/lib/mock/ai-data";
import { mockCompanies, mockContacts, mockLeads } from "@/lib/mock/domain-data";

export type ResultKind = "nav" | "command" | "company" | "lead" | "contact" | "agent";

export interface SearchResult {
  kind: ResultKind;
  id: string;
  title: string;
  subtitle: string;
  href?: string;
  permission?: string | null;
  icon: string;
}

// --- fuzzy subsequence scoring ----------------------------------------------

export function fuzzyScore(query: string, text: string): number {
  const q = query.toLowerCase();
  const t = text.toLowerCase();
  if (!q) return 0.001; // empty query keeps everything (low score)
  if (t.includes(q)) return 100 - t.indexOf(q); // contiguous match ranks highest
  let qi = 0;
  let score = 0;
  let streak = 0;
  for (let ti = 0; ti < t.length && qi < q.length; ti++) {
    if (t[ti] === q[qi]) {
      qi++;
      streak++;
      score += streak; // reward consecutive matches
    } else {
      streak = 0;
    }
  }
  return qi === q.length ? score : -1; // -1 = not a subsequence
}

// --- the index ---------------------------------------------------------------

function buildIndex(): SearchResult[] {
  const nav: SearchResult[] = NAV_ITEMS.map((n) => ({
    kind: "nav", id: n.href, title: n.label, subtitle: n.description, href: n.href,
    permission: n.permission, icon: n.icon,
  }));
  const companies: SearchResult[] = mockCompanies.map((c) => ({
    kind: "company", id: c.id, title: c.name, subtitle: `${c.industry} · ${c.location}`,
    href: "/sales/companies", permission: "can_view_companies", icon: "🏢",
  }));
  const leads: SearchResult[] = mockLeads.map((l) => ({
    kind: "lead", id: l.id, title: l.id, subtitle: `${l.source} · ${l.status}`,
    href: "/sales/leads", permission: "can_view_leads", icon: "🎯",
  }));
  const contacts: SearchResult[] = mockContacts.map((c) => ({
    kind: "contact", id: c.id, title: c.name, subtitle: c.title,
    href: "/sales/contacts", permission: "can_view_contacts", icon: "👤",
  }));
  const agents: SearchResult[] = mockAgents.map((a) => ({
    kind: "agent", id: a.id, title: a.name, subtitle: a.description,
    href: "/agents/registry", permission: "can_view_executions", icon: "🤖",
  }));
  return [...nav, ...companies, ...leads, ...contacts, ...agents];
}

let _index: SearchResult[] | null = null;

export function search(query: string, extra: SearchResult[] = [], limit = 12): SearchResult[] {
  if (!_index) _index = buildIndex();
  const pool = [..._index, ...extra];
  return pool
    .map((r) => ({ r, s: Math.max(fuzzyScore(query, r.title), fuzzyScore(query, r.subtitle) * 0.5) }))
    .filter((x) => x.s > -1)
    .sort((a, b) => b.s - a.s)
    .slice(0, limit)
    .map((x) => x.r);
}
