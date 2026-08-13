// Realistic mock domain data for the Sales section when mocks are enabled.

import type {
  AnalyticsOverview,
  Campaign,
  Company,
  Contact,
  Deal,
  Lead,
  Meeting,
  TimelineEntry,
} from "@/lib/api/domain-types";

const meta = {
  source: "manual",
  created_by_ai: false,
  confidence: 1,
  tags: [],
  language: "en",
};

export const mockCompanies: Company[] = [
  { id: "company_1", name: "Nimbus Logistics", domain: "nimbus.io", industry: "Logistics", size: "201-500", country: "US", location: "Chicago", revenue_range: "$50M-100M", employees: 340, website: "https://nimbus.io", description: "Freight optimization platform.", market_segment: "Mid-market", business_model: "SaaS", growth_stage: "growth", technology_stack: ["AWS", "Snowflake"], status: "ACTIVE", version: 3, metadata: meta },
  { id: "company_2", name: "Vertex Health", domain: "vertexhealth.com", industry: "Healthcare", size: "1001-5000", country: "US", location: "Boston", revenue_range: "$100M-500M", employees: 2100, website: "https://vertexhealth.com", description: "Care coordination software.", market_segment: "Enterprise", business_model: "SaaS", growth_stage: "mature", technology_stack: ["Azure"], status: "ENRICHED", version: 2, metadata: { ...meta, source: "enrichment" } },
  { id: "company_3", name: "Delta Robotics", domain: "deltarobotics.ai", industry: "Manufacturing", size: "51-200", country: "DE", location: "Munich", revenue_range: "$10M-50M", employees: 120, website: "https://deltarobotics.ai", description: "Industrial automation.", market_segment: "Mid-market", business_model: "Hardware+SaaS", growth_stage: "growth", technology_stack: ["GCP", "ROS"], status: "NEW", version: 1, metadata: meta },
];

export const mockContacts: Contact[] = [
  { id: "contact_1", company_id: "company_1", name: "Jordan Blake", role: "VP Ops", title: "VP Operations", email: "jordan@nimbus.io", phone: "+1 312 555 0101", location: "Chicago", department: "Operations", decision_power: "decision_maker", influence_level: 0.8, relationship_strength: 0.6, status: "ENGAGED", version: 2 },
  { id: "contact_2", company_id: "company_2", name: "Priya Nair", role: "Director", title: "Director of IT", email: "priya@vertexhealth.com", phone: "+1 617 555 0144", location: "Boston", department: "IT", decision_power: "influencer", influence_level: 0.6, relationship_strength: 0.4, status: "CONNECTED", version: 1 },
  { id: "contact_3", company_id: "company_3", name: "Marco Feld", role: "CTO", title: "Chief Technology Officer", email: "marco@deltarobotics.ai", phone: "+49 89 555 0199", location: "Munich", department: "Engineering", decision_power: "decision_maker", influence_level: 0.9, relationship_strength: 0.3, status: "IDENTIFIED", version: 1 },
];

export const mockLeads: Lead[] = [
  { id: "lead_1", company_id: "company_1", contact_id: "contact_1", source: "inbound", owner: "user_owner", status: "QUALIFIED", priority: "high", lead_score: 0.82, intent_score: 0.74, fit_score: 0.9, engagement_score: 0.55, version: 3 },
  { id: "lead_2", company_id: "company_2", contact_id: "contact_2", source: "campaign", owner: "user_owner", status: "CONTACTED", priority: "medium", lead_score: 0.61, intent_score: 0.5, fit_score: 0.7, engagement_score: 0.3, version: 2 },
  { id: "lead_3", company_id: "company_3", contact_id: "contact_3", source: "outbound", owner: "user_sam", status: "NEW", priority: "urgent", lead_score: 0.4, intent_score: 0.3, fit_score: 0.85, engagement_score: 0.1, version: 1 },
];

export const mockDeals: Deal[] = [
  { id: "deal_1", company_id: "company_1", lead_id: "lead_1", owner: "user_owner", stage: "PROPOSAL", value: 96000, currency: "USD", probability: 0.6, expected_close_date: "2026-08-30", version: 4 },
  { id: "deal_2", company_id: "company_2", lead_id: "lead_2", owner: "user_owner", stage: "QUALIFICATION", value: 210000, currency: "USD", probability: 0.35, expected_close_date: "2026-10-15", version: 2 },
  { id: "deal_3", company_id: "company_3", lead_id: null, owner: "user_sam", stage: "DISCOVERY", value: 64000, currency: "USD", probability: 0.2, expected_close_date: "2026-11-01", version: 1 },
];

export const mockCampaigns: Campaign[] = [
  { id: "campaign_1", name: "Q3 Enterprise Outbound", type: "email", owner: "user_owner", status: "RUNNING", channels: ["email", "linkedin"], lead_ids: ["lead_1", "lead_2"], objectives: { meetings: 25 }, metrics: { sent: 1200, opened: 540, replied: 88 }, version: 5 },
  { id: "campaign_2", name: "Healthcare Nurture", type: "content", owner: "user_owner", status: "DRAFT", channels: ["email"], lead_ids: [], objectives: {}, metrics: {}, version: 1 },
];

export const mockMeetings: Meeting[] = [
  { id: "meeting_1", title: "Nimbus — Proposal Review", participants: ["user_owner", "contact_1"], company_id: "company_1", lead_id: "lead_1", deal_id: "deal_1", scheduled_at: "2026-07-18T15:00:00Z", duration_minutes: 45, notes: "", status: "SCHEDULED", version: 1 },
  { id: "meeting_2", title: "Vertex — Discovery", participants: ["user_owner", "contact_2"], company_id: "company_2", lead_id: "lead_2", deal_id: null, scheduled_at: "2026-07-14T13:00:00Z", duration_minutes: 30, notes: "Strong interest in coordination module.", status: "COMPLETED", version: 2 },
];

export const mockTimeline: Record<string, TimelineEntry[]> = {
  lead_1: [
    { id: "tl1", entity_type: "lead", entity_id: "lead_1", event_type: "created", timestamp: "2026-07-01T09:00:00Z", actor: "user_owner", metadata: { status: "NEW" } },
    { id: "tl2", entity_type: "lead", entity_id: "lead_1", event_type: "enriched", timestamp: "2026-07-02T10:30:00Z", actor: "system", metadata: {} },
    { id: "tl3", entity_type: "lead", entity_id: "lead_1", event_type: "state_changed", timestamp: "2026-07-03T11:00:00Z", actor: "user_owner", metadata: { from: "ENRICHED", to: "QUALIFIED" } },
    { id: "tl4", entity_type: "lead", entity_id: "lead_1", event_type: "state_changed", timestamp: "2026-07-05T14:20:00Z", actor: "user_owner", metadata: { from: "QUALIFIED", to: "CONTACTED" } },
  ],
};

export const mockAnalytics: AnalyticsOverview = {
  leads: { total: 3, by_status: { NEW: 1, CONTACTED: 1, QUALIFIED: 1 }, won: 0, conversion_rate: 0 },
  deals: { total: 3, open: 3, by_stage: { DISCOVERY: 1, QUALIFICATION: 1, PROPOSAL: 1 }, pipeline_value: 370000, weighted_pipeline_value: 145600, won: 0, won_value: 0, conversion_rate: 0 },
  activity: { communications: 42, communications_by_type: { email: 30, call: 8, linkedin: 4 }, meetings: 2 },
  campaigns: { total: 2, by_status: { RUNNING: 1, DRAFT: 1 } },
};
