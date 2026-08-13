// Mock data for the Sales Intelligence surfaces.

import type {
  BuyingCommittee,
  ResearchRequest,
  SignalDto,
  UnifiedIntelligence,
} from "@/lib/api/intelligence-types";

export const mockSignals: SignalDto[] = [
  { id: "sig_1", source: "crunchbase", category: "funding", subject_type: "company", subject_id: "company_1", title: "Series B — $40M", summary: "Led by Sequoia; expanding logistics AI.", confidence: 0.92, importance: 0.9, signal_time: "2026-07-18T10:00:00Z", ai_generated: false },
  { id: "sig_2", source: "linkedin", category: "hiring", subject_type: "company", subject_id: "company_1", title: "Hiring 12 SDRs", summary: "Rapid GTM expansion signal.", confidence: 0.7, importance: 0.7, signal_time: "2026-07-17T14:00:00Z", ai_generated: true },
  { id: "sig_3", source: "news", category: "leadership_change", subject_type: "company", subject_id: "company_1", title: "New CRO hired", summary: "Ex-Salesforce CRO joins Nimbus.", confidence: 0.85, importance: 0.8, signal_time: "2026-07-15T09:00:00Z", ai_generated: false },
  { id: "sig_4", source: "gmail", category: "email", subject_type: "lead", subject_id: "lead_1", title: "Replied to outreach", summary: "Positive reply, asked for a demo.", confidence: 0.99, importance: 0.85, signal_time: "2026-07-16T11:20:00Z", ai_generated: false },
];

export const mockCommittee: BuyingCommittee = {
  members: [
    { contact_id: "contact_1", name: "Jordan Blake", role: "champion", influence: 0.82, authority: 0.6, confidence: 0.8, known: true },
    { contact_id: "contact_2", name: "Priya Nair", role: "economic_buyer", influence: 0.7, authority: 0.9, confidence: 0.6, known: true },
    { contact_id: "contact_3", name: "Unknown (CTO)", role: "technical_buyer", influence: 0.65, authority: 0.75, confidence: 0.3, known: false },
    { contact_id: "contact_4", name: "Marco Feld", role: "blocker", influence: 0.5, authority: 0.4, confidence: 0.5, known: true },
  ],
  decision_flow: [],
  communication_graph: [],
  unknown_members: 1,
};

export const mockUnified: UnifiedIntelligence = {
  subject_type: "lead",
  subject_id: "lead_1",
  signals: mockSignals.filter((s) => s.subject_id === "lead_1"),
  profiles: {
    psychological: { payload: { style: "analytical", risk_tolerance: "low", motivators: ["ROI", "reliability"] }, confidence: 0.74, version: 2 },
    pain_point: { payload: { primary: "manual routing overhead", secondary: "fragmented tooling" }, confidence: 0.68, version: 1 },
    communication: { payload: { channel: "email", tone: "concise", cadence: "weekly" }, confidence: 0.7, version: 1 },
  },
  scores: {
    intent: { value: 0.82, confidence: 0.8 },
    fit: { value: 0.9, confidence: 0.85 },
    lead: { value: 0.86, confidence: 0.82 },
    engagement: { value: 0.55, confidence: 0.6 },
    champion: { value: 0.78, confidence: 0.7 },
    buying_readiness: { value: 0.64, confidence: 0.65 },
  },
  predictions: {
    lead_conversion: { value: 0.62, explanation: "Strong fit + active engagement; procurement slow.", confidence: 0.7 },
    meeting_probability: { value: 0.71, explanation: "Replied positively to outreach.", confidence: 0.68 },
  },
  recommendations: {
    next_action: { action: "Book a 30-min technical demo with the CTO", priority: "high" },
    channel: { channel: "email", rationale: "Prefers async, concise communication" },
    stakeholders: { add: ["contact_3 (CTO)"], reason: "Technical buyer not yet engaged" },
  },
  company_intelligence: { payload: { revenue: "$50M", employees: 340, growth_stage: "growth", tech_stack: ["AWS", "Snowflake"], icp_match: 0.88 }, confidence: 0.85 },
  competitive_intelligence: { payload: { primary_competitor: "Acme Freight", migration_risk: "low", differentiators: ["AI routing"] }, confidence: 0.6 },
  digital_footprint: { payload: { website: "nimbus.io", linkedin: "nimbus-logistics", tech: ["Segment", "HubSpot"] }, confidence: 0.7 },
  buying_committee: mockCommittee,
  relationships: [
    { type: "company", id: "company_1" },
    { type: "contact", id: "contact_1" },
    { type: "deal", id: "deal_1" },
    { type: "company", id: "company_3" },
  ],
  confidence: 0.74,
  freshness: "2026-07-18T10:00:00Z",
  facet_count: 14,
  research_status: "fresh",
};

export const mockResearch: ResearchRequest[] = [
  { id: "research_1", subject_type: "company", subject_id: "company_1", research_type: "deep_dive", status: "completed", requested_by: "user_owner", execution_id: "bexec_9", created_at: "2026-07-18T09:00:00Z", merged_facets: ["company", "competitive", "profile.psychological"] },
  { id: "research_2", subject_type: "lead", subject_id: "lead_1", research_type: "buying_committee", status: "running", requested_by: "user_owner", execution_id: "bexec_12", created_at: "2026-07-19T08:30:00Z", merged_facets: [] },
];

export const mockSubjects = [
  { id: "lead_1", label: "Jordan Blake · Nimbus", type: "lead" },
  { id: "lead_2", label: "Priya Nair · Vertex", type: "lead" },
];
