// Typed Sales Intelligence services — the frontend's view of Phase 6.

import { apiRequest, useMocks } from "@/lib/api/client";
import type {
  ResearchRequest,
  SignalDto,
  UnifiedIntelligence,
} from "@/lib/api/intelligence-types";
import { mockResearch, mockSignals, mockUnified } from "@/lib/mock/intelligence-data";

const delay = (ms = 180) => new Promise((r) => setTimeout(r, ms));
const ws = { workspaceScoped: true } as const;

export const intelligenceApi = {
  async unified(subjectType: string, subjectId: string): Promise<UnifiedIntelligence> {
    if (useMocks) return (await delay(), { ...mockUnified, subject_type: subjectType, subject_id: subjectId });
    return apiRequest<UnifiedIntelligence>(`/intelligence/${subjectType}/${subjectId}`, ws);
  },
};

export const signalsApi = {
  async recent(): Promise<SignalDto[]> {
    if (useMocks) return (await delay(), mockSignals);
    return apiRequest<SignalDto[]>("/intelligence/signals/recent", ws);
  },
  async forSubject(subjectType: string, subjectId: string): Promise<SignalDto[]> {
    if (useMocks) return (await delay(), mockSignals.filter((s) => s.subject_id === subjectId));
    return apiRequest<SignalDto[]>(`/intelligence/${subjectType}/${subjectId}/signals`, ws);
  },
};

export const researchApi = {
  async list(): Promise<ResearchRequest[]> {
    if (useMocks) return (await delay(), mockResearch);
    return apiRequest<ResearchRequest[]>("/intelligence/research", ws);
  },
  async request(subjectType: string, subjectId: string, researchType: string): Promise<ResearchRequest> {
    if (useMocks) return (await delay(), { ...mockResearch[1], id: `research_${Date.now()}`, research_type: researchType, status: "queued" });
    return apiRequest<ResearchRequest>("/intelligence/research", { ...ws, method: "POST", body: { subject_type: subjectType, subject_id: subjectId, research_type: researchType } });
  },
};
