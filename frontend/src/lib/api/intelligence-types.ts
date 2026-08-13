// Sales Intelligence (Phase 6) wire types.

export interface UnifiedIntelligence {
  subject_type: string;
  subject_id: string;
  signals: SignalDto[];
  profiles: Record<string, { payload: Record<string, unknown>; confidence: number; version: number }>;
  scores: Record<string, { value: number; confidence: number }>;
  predictions: Record<string, { value: number; explanation: string; confidence: number }>;
  recommendations: Record<string, Record<string, unknown>>;
  company_intelligence: { payload: Record<string, unknown>; confidence: number } | null;
  competitive_intelligence: { payload: Record<string, unknown>; confidence: number } | null;
  digital_footprint: { payload: Record<string, unknown>; confidence: number } | null;
  buying_committee: BuyingCommittee;
  relationships: Array<{ type: string; id: string }>;
  confidence: number;
  freshness: string | null;
  facet_count: number;
  research_status: string;
}

export interface SignalDto {
  id: string;
  source: string;
  category: string;
  subject_type: string;
  subject_id: string;
  title: string;
  summary: string;
  confidence: number;
  importance: number;
  signal_time: string;
  ai_generated: boolean;
}

export interface CommitteeMember {
  contact_id: string;
  name: string;
  role: string;
  influence: number;
  authority: number;
  confidence: number;
  known: boolean;
}

export interface BuyingCommittee {
  members: CommitteeMember[];
  decision_flow: unknown[];
  communication_graph: unknown[];
  unknown_members: number;
}

export interface ResearchRequest {
  id: string;
  subject_type: string;
  subject_id: string;
  research_type: string;
  status: string;
  requested_by: string | null;
  execution_id: string | null;
  created_at: string;
  merged_facets: string[];
}

export interface IntelSubject {
  id: string;
  label: string;
  type: string;
}
