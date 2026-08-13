// Phase 2 domain wire types — mirror the backend domain schemas.

export interface EntityMetadata {
  source: string;
  created_by_ai: boolean;
  confidence: number;
  tags: string[];
  language: string;
}

export interface Company {
  id: string;
  name: string;
  domain: string;
  industry: string;
  size: string;
  country: string;
  location: string;
  revenue_range: string;
  employees: number | null;
  website: string;
  description: string;
  market_segment: string;
  business_model: string;
  growth_stage: string;
  technology_stack: string[];
  status: string;
  version: number;
  metadata: EntityMetadata;
}

export interface Contact {
  id: string;
  company_id: string | null;
  name: string;
  role: string;
  title: string;
  email: string;
  phone: string;
  location: string;
  department: string;
  decision_power: string;
  influence_level: number;
  relationship_strength: number;
  status: string;
  version: number;
}

export interface Lead {
  id: string;
  company_id: string | null;
  contact_id: string | null;
  source: string;
  owner: string | null;
  status: string;
  priority: string;
  lead_score: number;
  intent_score: number;
  fit_score: number;
  engagement_score: number;
  version: number;
}

export interface Deal {
  id: string;
  company_id: string | null;
  lead_id: string | null;
  owner: string | null;
  stage: string;
  value: number;
  currency: string;
  probability: number;
  expected_close_date: string | null;
  version: number;
}

export interface Campaign {
  id: string;
  name: string;
  type: string;
  owner: string | null;
  status: string;
  channels: string[];
  lead_ids: string[];
  objectives: Record<string, unknown>;
  metrics: Record<string, unknown>;
  version: number;
}

export interface Meeting {
  id: string;
  title: string;
  participants: string[];
  company_id: string | null;
  lead_id: string | null;
  deal_id: string | null;
  scheduled_at: string | null;
  duration_minutes: number;
  notes: string;
  status: string;
  version: number;
}

export interface TimelineEntry {
  id: string;
  entity_type: string;
  entity_id: string;
  event_type: string;
  timestamp: string;
  actor: string | null;
  metadata: Record<string, unknown>;
}

export interface AnalyticsOverview {
  leads: {
    total: number;
    by_status: Record<string, number>;
    won: number;
    conversion_rate: number;
  };
  deals: {
    total: number;
    open: number;
    by_stage: Record<string, number>;
    pipeline_value: number;
    weighted_pipeline_value: number;
    won: number;
    won_value: number;
    conversion_rate: number;
  };
  activity: {
    communications: number;
    communications_by_type: Record<string, number>;
    meetings: number;
  };
  campaigns: { total: number; by_status: Record<string, number> };
}
