// Mock data for the Execution OS surfaces (mocks mode).

import type {
  Approval,
  Automation,
  AutomationTemplate,
  ExecutionSummary,
  HistoryEntry,
  OpsMetrics,
  QueueSnapshot,
} from "@/lib/api/operations-types";

export const mockExecutions: ExecutionSummary[] = [
  { id: "bexec_01", execution_type: "lead.import", entity_type: null, entity_id: null, trigger: "api", priority: "high", queue: "import", status: "COMPLETED", progress: 1, retry_count: 0, execution_time_ms: 320, execution_cost_usd: 0, depends_on: [], workflow_reference: null, ai_execution_id: null, created_at: "2026-07-19T09:00:00Z", created_by: "user_owner", version: 3 },
  { id: "bexec_02", execution_type: "ai.agent", entity_type: "lead", entity_id: "lead_1", trigger: "automation", priority: "normal", queue: "ai", status: "RUNNING", progress: 0.5, retry_count: 0, execution_time_ms: 0, execution_cost_usd: 0.021, depends_on: ["bexec_01"], workflow_reference: "acme:na:wf_1", ai_execution_id: "exec_a1", created_at: "2026-07-19T09:01:00Z", created_by: "system", version: 2 },
  { id: "bexec_03", execution_type: "ai.agent", entity_type: "lead", entity_id: "lead_1", trigger: "automation", priority: "normal", queue: "ai", status: "WAITING_APPROVAL", progress: 0, retry_count: 0, execution_time_ms: 0, execution_cost_usd: 0, depends_on: ["bexec_02"], workflow_reference: null, ai_execution_id: null, created_at: "2026-07-19T09:02:00Z", created_by: "system", version: 2 },
  { id: "bexec_04", execution_type: "notification.send", entity_type: null, entity_id: null, trigger: "automation", priority: "low", queue: "notification", status: "BLOCKED", progress: 0, retry_count: 0, execution_time_ms: 0, execution_cost_usd: 0, depends_on: ["bexec_03"], workflow_reference: null, ai_execution_id: null, created_at: "2026-07-19T09:02:10Z", created_by: "system", version: 1 },
  { id: "bexec_05", execution_type: "crm.update_lead", entity_type: "lead", entity_id: "lead_2", trigger: "manual", priority: "normal", queue: "crm", status: "FAILED", progress: 0, retry_count: 3, execution_time_ms: 140, execution_cost_usd: 0, depends_on: [], workflow_reference: null, ai_execution_id: null, created_at: "2026-07-19T08:40:00Z", created_by: "user_owner", version: 8 },
];

export const mockQueues: QueueSnapshot[] = [
  { queue: "ai", pending: 2, running: 1, waiting: 1, retrying: 0, failed: 0, completed: 12, total: 16 },
  { queue: "crm", pending: 0, running: 0, waiting: 0, retrying: 0, failed: 1, completed: 8, total: 9 },
  { queue: "import", pending: 0, running: 0, waiting: 0, retrying: 0, failed: 0, completed: 3, total: 3 },
  { queue: "notification", pending: 1, running: 0, waiting: 0, retrying: 0, failed: 0, completed: 22, total: 23 },
  { queue: "communication", pending: 0, running: 0, waiting: 0, retrying: 0, failed: 0, completed: 5, total: 5 },
  { queue: "default", pending: 0, running: 0, waiting: 0, retrying: 0, failed: 0, completed: 4, total: 4 },
];

export const mockAutomations: Automation[] = [
  { id: "auto_1", name: "New Lead Pipeline", description: "Enrich, profile, and route new leads.", trigger: { kind: "event", event_type: "lead.created", cron: null, interval_seconds: null }, condition: null, steps: [{ execution_type: "ai.agent", inputs: {}, requires_approval: false, depends_on_previous: true }, { execution_type: "ai.agent", inputs: {}, requires_approval: false, depends_on_previous: true }, { execution_type: "notification.send", inputs: {}, requires_approval: false, depends_on_previous: true }], enabled: true, template_key: "new_lead_pipeline", run_count: 42 },
  { id: "auto_2", name: "Inbound Lead", description: "Fast-track high-intent inbound leads.", trigger: { kind: "event", event_type: "lead.created", cron: null, interval_seconds: null }, condition: { field: "lead_score", cmp: "gte", value: 0.8 }, steps: [{ execution_type: "ai.agent", inputs: {}, requires_approval: true, depends_on_previous: true }], enabled: true, template_key: "inbound_lead", run_count: 11 },
];

export const mockTemplates: AutomationTemplate[] = [
  { key: "new_lead_pipeline", name: "New Lead Pipeline", description: "Enrich, profile, and route every newly created lead.", trigger: { kind: "event", event_type: "lead.created" }, steps: [{}, {}, {}] },
  { key: "inbound_lead", name: "Inbound Lead", description: "Fast-track high-intent inbound leads to outreach.", trigger: { kind: "event", event_type: "lead.created" }, steps: [{}, {}] },
  { key: "meeting_follow_up", name: "Meeting Follow-up", description: "Summarize a finished meeting and notify the owner.", trigger: { kind: "event", event_type: "meeting.completed" }, steps: [{}, {}] },
  { key: "deal_won_onboarding", name: "Customer Onboarding", description: "Kick off onboarding when a deal is won.", trigger: { kind: "event", event_type: "deal.won" }, steps: [{}] },
  { key: "re_engagement_campaign", name: "Re-engagement Campaign", description: "Re-engage cold leads on a schedule.", trigger: { kind: "scheduled", interval_seconds: 86400 }, steps: [{}] },
];

export const mockApprovals: Approval[] = [
  { id: "appr_1", execution_id: "bexec_03", action: "ai.agent", state: "pending", current_step: 0, steps: [{ name: "manager", required_role: "sales_manager", state: "pending" }], created_at: "2026-07-19T09:02:05Z" },
];

export const mockHistory: Record<string, HistoryEntry[]> = {
  bexec_02: [
    { id: "h1", execution_id: "bexec_02", kind: "input", timestamp: "2026-07-19T09:01:00Z", actor: "system", data: { execution_type: "ai.agent" } },
    { id: "h2", execution_id: "bexec_02", kind: "status_change", timestamp: "2026-07-19T09:01:00Z", actor: "system", data: { from: "CREATED", to: "QUEUED" } },
    { id: "h3", execution_id: "bexec_02", kind: "status_change", timestamp: "2026-07-19T09:01:01Z", actor: "system", data: { from: "QUEUED", to: "RUNNING" } },
  ],
};

export const mockMetrics: OpsMetrics = {
  total: 60,
  completed: 52,
  failed: 3,
  success_rate: 0.945,
  failure_rate: 0.055,
  avg_execution_ms: 410,
  avg_retries: 0.18,
  total_cost_usd: 3.42,
  avg_cost_usd: 0.057,
  by_status: { COMPLETED: 52, RUNNING: 1, WAITING_APPROVAL: 1, BLOCKED: 1, FAILED: 3, QUEUED: 2 },
  by_queue: { ai: 16, crm: 9, notification: 23, import: 3, communication: 5, default: 4 },
  by_type: { "ai.agent": 16, "notification.send": 23, "crm.update_lead": 9, "lead.import": 3, generic: 9 },
};
