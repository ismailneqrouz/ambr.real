// Realistic mock data for the AI Control Center (mocks mode).

import type {
  AgentDef,
  Approval,
  CostSummary,
  ExecutionSummary,
  HealthOverview,
  ToolDef,
} from "@/lib/api/ai-types";

export const mockAgents: AgentDef[] = [
  { id: "agent_psych", name: "Psychology Profile Agent", version: "1.2.0", provider: "crewai", workflow_name: "psych_profile", description: "Builds a buyer psychology profile.", capabilities: ["profiling"], required_context: ["account", "contact"], allowed_tools: ["tool_openai"], required_permissions: ["can_view_leads"], memory_access: "read_write", priority: 3, health: "healthy", status: "active", tags: ["intelligence"], requires_approval: false },
  { id: "agent_research", name: "Company Research Agent", version: "2.0.1", provider: "crewai", workflow_name: "company_research", description: "Enriches company intelligence.", capabilities: ["research"], required_context: ["company"], allowed_tools: ["tool_apollo", "tool_playwright"], required_permissions: ["can_view_companies"], memory_access: "read", priority: 4, health: "healthy", status: "active", tags: ["enrichment"], requires_approval: false },
  { id: "agent_email", name: "Email Generator", version: "1.5.0", provider: "crewai", workflow_name: "email_gen", description: "Drafts personalized outreach.", capabilities: ["copywriting"], required_context: ["lead", "contact"], allowed_tools: ["tool_openai", "tool_gmail"], required_permissions: ["can_send_communications"], memory_access: "read", priority: 5, health: "warning", status: "active", tags: ["outreach"], requires_approval: true },
  { id: "agent_negotiation", name: "Negotiation Strategy Agent", version: "0.9.0", provider: "crewai", workflow_name: "negotiation", description: "Recommends negotiation moves.", capabilities: ["strategy"], required_context: ["deal"], allowed_tools: ["tool_anthropic"], required_permissions: ["can_view_deals"], memory_access: "read", priority: 2, health: "healthy", status: "draft", tags: ["deals"], requires_approval: false },
];

export const mockTools: ToolDef[] = [
  { id: "tool_openai", name: "OpenAI", provider: "openai", version: "1.0", authentication: "api_key", scopes: ["chat"], rate_limit_per_minute: 500, health: "healthy", latency_ms_p95: 850, status: "active", unit_cost_usd: 0.01 },
  { id: "tool_anthropic", name: "Anthropic", provider: "anthropic", version: "1.0", authentication: "api_key", scopes: ["messages"], rate_limit_per_minute: 400, health: "healthy", latency_ms_p95: 780, status: "active", unit_cost_usd: 0.012 },
  { id: "tool_apollo", name: "Apollo", provider: "apollo", version: "3.1", authentication: "api_key", scopes: ["people", "companies"], rate_limit_per_minute: 120, health: "healthy", latency_ms_p95: 320, status: "active", unit_cost_usd: 0.004 },
  { id: "tool_gmail", name: "Gmail", provider: "google", version: "1.0", authentication: "oauth", scopes: ["send"], rate_limit_per_minute: 100, health: "warning", latency_ms_p95: 260, status: "active", unit_cost_usd: 0 },
  { id: "tool_playwright", name: "Playwright", provider: "internal", version: "1.0", authentication: "none", scopes: ["browse"], rate_limit_per_minute: 60, health: "healthy", latency_ms_p95: 1400, status: "active", unit_cost_usd: 0 },
];

export const mockExecutions: ExecutionSummary[] = [
  { id: "exec_9a01", agent_name: "Company Research Agent", status: "COMPLETED", workflow_id: "acme:na:company_research:wf_1", priority: 4, queue: "default", retries: 0, duration_ms: 1240, cost_usd: 0.021, tokens: 812, confidence: 0.88, created_at: "2026-07-18T12:01:00Z", lead_id: "lead_1", requires_approval: false },
  { id: "exec_9a02", agent_name: "Psychology Profile Agent", status: "RUNNING", workflow_id: "acme:na:psych_profile:wf_2", priority: 3, queue: "default", retries: 0, duration_ms: 0, cost_usd: 0.0, tokens: 0, confidence: 0.0, created_at: "2026-07-18T12:03:10Z", lead_id: "lead_2", requires_approval: false },
  { id: "exec_9a03", agent_name: "Email Generator", status: "WAITING", workflow_id: null, priority: 5, queue: "default", retries: 0, duration_ms: 0, cost_usd: 0.0, tokens: 0, confidence: 0.0, created_at: "2026-07-18T12:04:40Z", lead_id: "lead_1", requires_approval: true },
  { id: "exec_9a04", agent_name: "Company Research Agent", status: "FAILED", workflow_id: "acme:na:company_research:wf_3", priority: 4, queue: "default", retries: 2, duration_ms: 640, cost_usd: 0.006, tokens: 240, confidence: 0.0, created_at: "2026-07-18T11:40:00Z", lead_id: "lead_3", requires_approval: false },
];

export const mockCost: CostSummary = {
  daily_usd: 4.82,
  monthly_usd: 118.4,
  total_usd: 412.9,
  daily_budget_usd: 83.33,
  remaining_daily_usd: 78.51,
  forecast_month_usd: 144.6,
  by_agent: { "Company Research Agent": 62.1, "Psychology Profile Agent": 38.4, "Email Generator": 17.9 },
  by_dimension: { model: 96.2, tool: 18.0, video: 0, call: 4.2, storage: 0, embedding: 0 },
};

export const mockHealth: HealthOverview = {
  overall: "warning",
  dependencies: [
    { name: "crewai", state: "healthy", latency_ms: 40, detail: "", updated_at: "2026-07-18T12:05:00Z" },
    { name: "temporal", state: "healthy", latency_ms: 12, detail: "", updated_at: "2026-07-18T12:05:00Z" },
    { name: "openai", state: "healthy", latency_ms: 850, detail: "", updated_at: "2026-07-18T12:05:00Z" },
    { name: "anthropic", state: "healthy", latency_ms: 780, detail: "", updated_at: "2026-07-18T12:05:00Z" },
    { name: "gemini", state: "warning", latency_ms: 2100, detail: "elevated latency", updated_at: "2026-07-18T12:05:00Z" },
    { name: "twilio", state: "healthy", latency_ms: 130, detail: "", updated_at: "2026-07-18T12:05:00Z" },
    { name: "playwright", state: "healthy", latency_ms: 1400, detail: "", updated_at: "2026-07-18T12:05:00Z" },
    { name: "redis", state: "healthy", latency_ms: 3, detail: "", updated_at: "2026-07-18T12:05:00Z" },
    { name: "neo4j", state: "healthy", latency_ms: 22, detail: "", updated_at: "2026-07-18T12:05:00Z" },
    { name: "postgres", state: "healthy", latency_ms: 8, detail: "", updated_at: "2026-07-18T12:05:00Z" },
    { name: "vector_db", state: "warning", latency_ms: 340, detail: "reindexing", updated_at: "2026-07-18T12:05:00Z" },
    { name: "internal_sdk", state: "healthy", latency_ms: 1, detail: "", updated_at: "2026-07-18T12:05:00Z" },
  ],
};

export const mockApprovals: Approval[] = [
  { id: "appr_1", execution_id: "exec_9a03", action: "send_email", reason: "agent Email Generator requires approval", state: "pending", requested_by: "user_owner", created_at: "2026-07-18T12:04:41Z" },
];
