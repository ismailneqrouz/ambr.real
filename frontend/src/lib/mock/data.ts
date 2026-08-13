// Realistic mock data used when NEXT_PUBLIC_AMBR_USE_MOCKS is enabled, so the
// frontend shell runs standalone during the foundation phase. The shapes match
// the API types exactly, so switching to the live backend is transparent.

import type {
  AgentSummary,
  AppNotification,
  AuditRecord,
  FeatureState,
  Lead,
  Me,
  Role,
  Workspace,
} from "@/lib/api/types";

export const mockWorkspaces: Workspace[] = [
  { id: "ws_default", name: "North America", slug: "na", organization_id: "org_acme" },
  { id: "ws_emea", name: "EMEA", slug: "emea", organization_id: "org_acme" },
  { id: "ws_apac", name: "APAC", slug: "apac", organization_id: "org_acme" },
];

export const mockMe: Me = {
  user: {
    id: "user_owner",
    email: "avery@acme.com",
    name: "Avery Chen",
    status: "active",
    organization_id: "org_acme",
    workspace_ids: mockWorkspaces.map((w) => w.id),
    role_ids: ["role_owner"],
  },
  tenant_id: "tenant_acme",
  permissions: [
    "can_view_leads",
    "can_edit_leads",
    "can_launch_campaigns",
    "can_execute_agents",
    "can_access_memory",
    "can_view_costs",
    "can_change_settings",
    "can_manage_users",
    "can_view_audit_log",
  ],
  workspaces: mockWorkspaces,
};

export const mockRoles: Role[] = [
  { id: "role_owner", name: "owner", description: "Full control", permissions: [], is_system: true },
  { id: "role_mgr", name: "sales_manager", description: "Runs campaigns & agents", permissions: [], is_system: true },
  { id: "role_rep", name: "sales_rep", description: "Works leads", permissions: [], is_system: true },
  { id: "role_analyst", name: "analyst", description: "Read-only analytics", permissions: [], is_system: true },
];

export const mockFeatures: FeatureState[] = [
  { feature: "ai_calls", enabled: true },
  { feature: "video_generation", enabled: false },
  { feature: "advanced_analytics", enabled: true },
  { feature: "new_agent_types", enabled: false },
  { feature: "experimental_features", enabled: false },
];

export const mockLeads: Lead[] = [
  { id: "lead_1", name: "Jordan Blake", company: "Nimbus Logistics", stage: "Qualified", value: 48000, owner: "Avery Chen", updated_at: "2026-07-16T14:20:00Z" },
  { id: "lead_2", name: "Priya Nair", company: "Vertex Health", stage: "Discovery", value: 120000, owner: "Sam Reed", updated_at: "2026-07-17T09:05:00Z" },
  { id: "lead_3", name: "Marco Feld", company: "Delta Robotics", stage: "Proposal", value: 96000, owner: "Avery Chen", updated_at: "2026-07-15T18:40:00Z" },
  { id: "lead_4", name: "Lena Osei", company: "Brightwave Media", stage: "Negotiation", value: 210000, owner: "Sam Reed", updated_at: "2026-07-17T11:12:00Z" },
  { id: "lead_5", name: "Tomas Vidal", company: "Cobalt Finance", stage: "Qualified", value: 64000, owner: "Avery Chen", updated_at: "2026-07-14T16:55:00Z" },
];

export const mockAgents: AgentSummary[] = [
  { id: "agent_sdr", name: "SDR Outreach", type: "outbound", status: "running", last_run: "2026-07-17T12:00:00Z", executions_today: 342 },
  { id: "agent_qual", name: "Lead Qualifier", type: "enrichment", status: "idle", last_run: "2026-07-17T08:30:00Z", executions_today: 128 },
  { id: "agent_followup", name: "Follow-up Composer", type: "nurture", status: "running", last_run: "2026-07-17T11:45:00Z", executions_today: 87 },
  { id: "agent_forecast", name: "Deal Forecaster", type: "analytics", status: "error", last_run: "2026-07-17T06:10:00Z", executions_today: 12 },
];

export const mockNotifications: AppNotification[] = [
  { id: "n1", title: "Campaign launched", body: "Q3 Enterprise Outbound is now running.", level: "success", read: false, created_at: "2026-07-17T12:01:00Z" },
  { id: "n2", title: "Agent error", body: "Deal Forecaster failed on run #4412.", level: "error", read: false, created_at: "2026-07-17T06:11:00Z" },
  { id: "n3", title: "New teammate", body: "Sam Reed joined the North America workspace.", level: "info", read: true, created_at: "2026-07-16T15:20:00Z" },
];

export const mockAudit: AuditRecord[] = [
  { id: "a1", action: "campaign.launched", actor_id: "user_owner", timestamp: "2026-07-17T12:01:00Z", target_type: "workflow", target_id: "wf_q3", reason: null },
  { id: "a2", action: "permission.changed", actor_id: "user_owner", timestamp: "2026-07-16T15:20:00Z", target_type: "user", target_id: "user_sam", reason: "promoted to sales_manager" },
  { id: "a3", action: "settings.changed", actor_id: "user_owner", timestamp: "2026-07-16T10:02:00Z", target_type: "config", target_id: "workspace:ai.max_daily_calls", reason: null },
];
