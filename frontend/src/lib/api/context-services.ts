// Typed Context Engine services — the frontend's view of Phase 3.

import { apiRequest, useMocks } from "@/lib/api/client";
import type { GroundedContext, MemoryRecord, SearchResult } from "@/lib/api/context-types";
import { mockGrounded, mockMemories, mockSearchResults } from "@/lib/mock/context-data";

const delay = (ms = 180) => new Promise((r) => setTimeout(r, ms));
const ws = { workspaceScoped: true } as const;

export const contextApi = {
  async grounded(entityType: string, entityId: string): Promise<GroundedContext> {
    if (useMocks) return (await delay(), mockGrounded);
    return apiRequest<GroundedContext>("/context/grounded", {
      ...ws,
      method: "POST",
      body: { entity_type: entityType, entity_id: entityId },
    });
  },

  async search(q: string): Promise<SearchResult[]> {
    if (useMocks) {
      await delay();
      return mockSearchResults.filter((r) => r.snippet.toLowerCase().includes(q.toLowerCase()) || q === "");
    }
    return apiRequest<SearchResult[]>(`/context/search?q=${encodeURIComponent(q)}`, ws);
  },
};

export const memoryApi = {
  async recall(q: string): Promise<MemoryRecord[]> {
    if (useMocks) {
      await delay();
      return mockMemories.filter((m) => m.content.toLowerCase().includes(q.toLowerCase()) || q === "");
    }
    return apiRequest<MemoryRecord[]>(`/context/memory/recall?q=${encodeURIComponent(q)}`, ws);
  },

  async remember(content: string, subjectType?: string, subjectId?: string): Promise<MemoryRecord> {
    if (useMocks) {
      await delay();
      return { id: `mem_${Date.now()}`, kind: "semantic", content, subject_type: subjectType ?? null, subject_id: subjectId ?? null, importance: 0.5, source: "manual" };
    }
    return apiRequest<MemoryRecord>("/context/memory", {
      ...ws,
      method: "POST",
      body: { content, subject_type: subjectType, subject_id: subjectId },
    });
  },
};

export const knowledgeSearchApi = {
  async search(q: string): Promise<Array<{ id: string; title: string; summary: string; score: number }>> {
    if (useMocks) {
      await delay();
      return mockGrounded.knowledge.filter((k) => k.summary.toLowerCase().includes(q.toLowerCase()) || q === "");
    }
    return apiRequest(`/context/knowledge/search?q=${encodeURIComponent(q)}`, ws);
  },
};
