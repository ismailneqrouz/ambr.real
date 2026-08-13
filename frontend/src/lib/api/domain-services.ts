// Typed domain services — the frontend's view of the Phase 2 data layer.
// Components import from here; they never call the client or fetch directly.

import { apiRequest, useMocks } from "@/lib/api/client";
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
import {
  mockAnalytics,
  mockCampaigns,
  mockCompanies,
  mockContacts,
  mockDeals,
  mockLeads,
  mockMeetings,
  mockTimeline,
} from "@/lib/mock/domain-data";

const delay = (ms = 180) => new Promise((r) => setTimeout(r, ms));
const ws = { workspaceScoped: true } as const;

export const companiesApi = {
  async list(): Promise<Company[]> {
    if (useMocks) return (await delay(), mockCompanies);
    return apiRequest<Company[]>("/companies", ws);
  },
};

export const contactsApi = {
  async list(): Promise<Contact[]> {
    if (useMocks) return (await delay(), mockContacts);
    return apiRequest<Contact[]>("/contacts", ws);
  },
};

export const leadsApi = {
  async list(): Promise<Lead[]> {
    if (useMocks) return (await delay(), mockLeads);
    return apiRequest<Lead[]>("/leads", ws);
  },
  async transition(id: string, target_state: string): Promise<Lead> {
    if (useMocks) return (await delay(), { ...mockLeads[0], id, status: target_state });
    return apiRequest<Lead>(`/leads/${id}/transition`, { ...ws, method: "POST", body: { target_state } });
  },
};

export const dealsApi = {
  async list(): Promise<Deal[]> {
    if (useMocks) return (await delay(), mockDeals);
    return apiRequest<Deal[]>("/deals", ws);
  },
};

export const campaignsApi = {
  async list(): Promise<Campaign[]> {
    if (useMocks) return (await delay(), mockCampaigns);
    return apiRequest<Campaign[]>("/campaigns", ws);
  },
};

export const meetingsApi = {
  async list(): Promise<Meeting[]> {
    if (useMocks) return (await delay(), mockMeetings);
    return apiRequest<Meeting[]>("/meetings", ws);
  },
};

export const timelineApi = {
  async forEntity(entityType: string, entityId: string): Promise<TimelineEntry[]> {
    if (useMocks) return (await delay(), mockTimeline[entityId] ?? []);
    return apiRequest<TimelineEntry[]>(`/timeline/${entityType}/${entityId}`, ws);
  },
};

export const analyticsApi = {
  async overview(): Promise<AnalyticsOverview> {
    if (useMocks) return (await delay(), mockAnalytics);
    return apiRequest<AnalyticsOverview>("/analytics/overview", ws);
  },
};
