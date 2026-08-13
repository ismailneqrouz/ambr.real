// Context & Memory Engine (Phase 3) wire types.

export interface SearchResult {
  source: "memory" | "knowledge";
  id: string;
  title: string;
  snippet: string;
  score: number;
}

export interface MemoryRecord {
  id: string;
  kind: string;
  content: string;
  subject_type: string | null;
  subject_id: string | null;
  importance: number;
  source: string;
  score?: number;
}

export interface GroundedContext {
  subject: Record<string, unknown>;
  subject_type: string;
  subject_id: string;
  base: { config?: Record<string, unknown>; enabled_features?: string[]; permissions?: string[] };
  related: Record<string, Array<Record<string, unknown>>>;
  graph: { nodes: Array<{ type: string; id: string }>; edges: unknown[] };
  timeline: Array<Record<string, unknown>>;
  memories: Array<{ id: string; content: string; kind: string; score: number }>;
  knowledge: Array<{ id: string; title: string; summary: string; score: number }>;
}
