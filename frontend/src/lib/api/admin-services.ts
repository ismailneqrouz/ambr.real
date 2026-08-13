// Typed Admin/Platform services — the frontend's view of Phase 8.

import { apiRequest, useMocks } from "@/lib/api/client";

const delay = (ms = 150) => new Promise((r) => setTimeout(r, ms));
const ws = { workspaceScoped: true } as const;

export interface HealthOverview {
  overall: string;
  dependencies: Array<{ name: string; state: string; latency_ms: number; detail: string }>;
  modules: Array<{ name: string; state: string; boundary: string }>;
  module_count: number;
}

export interface Invoice {
  plan: string;
  line_items: Array<{ description: string; amount_usd: number }>;
  total_usd: number;
  period: string;
}

export interface SecretMeta {
  id: string;
  name: string;
  provider: string;
  scope: string;
  hint: string;
  created_at: string;
}

const mockHealth: HealthOverview = {
  overall: "warning",
  dependencies: [
    { name: "crewai", state: "healthy", latency_ms: 40, detail: "" },
    { name: "temporal", state: "healthy", latency_ms: 12, detail: "" },
    { name: "postgres", state: "healthy", latency_ms: 8, detail: "" },
    { name: "redis", state: "healthy", latency_ms: 3, detail: "" },
    { name: "neo4j", state: "healthy", latency_ms: 22, detail: "" },
    { name: "vector_db", state: "warning", latency_ms: 340, detail: "reindexing" },
    { name: "openai", state: "healthy", latency_ms: 850, detail: "" },
    { name: "twilio", state: "healthy", latency_ms: 130, detail: "" },
  ],
  modules: [
    { name: "identity", state: "healthy", boundary: "identity" },
    { name: "crm", state: "healthy", boundary: "crm" },
    { name: "context", state: "healthy", boundary: "context" },
    { name: "ai_control_plane", state: "healthy", boundary: "ai" },
    { name: "execution_os", state: "healthy", boundary: "execution" },
    { name: "sales_intelligence", state: "healthy", boundary: "intelligence" },
    { name: "platform", state: "healthy", boundary: "platform" },
  ],
  module_count: 14,
};

const mockInvoice: Invoice = {
  plan: "enterprise",
  line_items: [
    { description: "enterprise plan", amount_usd: 2499 },
    { description: "executions_day overage (1200)", amount_usd: 12 },
  ],
  total_usd: 2511,
  period: "2026-07",
};

const mockSecrets: SecretMeta[] = [
  { id: "secret_1", name: "openai_api_key", provider: "openai", scope: "workspace", hint: "••••a1b2", created_at: "2026-07-01T09:00:00Z" },
  { id: "secret_2", name: "twilio_auth_token", provider: "twilio", scope: "organization", hint: "••••9f8e", created_at: "2026-06-20T10:00:00Z" },
  { id: "secret_3", name: "hubspot_api_key", provider: "hubspot", scope: "workspace", hint: "••••44cc", created_at: "2026-07-10T12:00:00Z" },
];

const mockModules = [
  { name: "crm", boundary: "crm", depends_on: ["core", "identity", "events"] },
  { name: "ai_control_plane", boundary: "ai", depends_on: ["core", "context", "configuration", "events"] },
  { name: "execution_os", boundary: "execution", depends_on: ["core", "ai_control_plane", "crm", "events"] },
  { name: "sales_intelligence", boundary: "intelligence", depends_on: ["core", "crm", "context", "execution_os", "events"] },
  { name: "platform", boundary: "platform", depends_on: ["core", "identity", "events"] },
];

export const adminApi = {
  async health(): Promise<HealthOverview> {
    if (useMocks) return (await delay(), mockHealth);
    return apiRequest<HealthOverview>("/admin/health");
  },
  async metrics(): Promise<{ counters: Record<string, number>; gauges: Record<string, number>; histograms: Record<string, { count: number; avg: number }> }> {
    if (useMocks) return (await delay(), { counters: { "http_requests_total{method=\"GET\",status=\"2xx\"}": 1284 }, gauges: {}, histograms: { "http_request_duration_ms{method=\"GET\"}": { count: 1284, avg: 41.2 } } });
    return apiRequest("/admin/metrics");
  },
  async invoice(): Promise<Invoice> {
    if (useMocks) return (await delay(), mockInvoice);
    return apiRequest<Invoice>("/admin/billing/invoice");
  },
  async subscription(): Promise<{ plan: string; price_usd: number; limits: Record<string, number> }> {
    if (useMocks) return (await delay(), { plan: "enterprise", price_usd: 2499, limits: { seats: 500, executions_day: 100000, tokens_day: 200000000, storage_mb: 1000000 } });
    return apiRequest("/admin/billing/subscription");
  },
  async usage(): Promise<Record<string, { used: number; limit: number | null; utilization: number | null }>> {
    if (useMocks) return (await delay(), { seats: { used: 87, limit: 500, utilization: 0.174 }, executions_day: { used: 41200, limit: 100000, utilization: 0.412 }, tokens_day: { used: 88000000, limit: 200000000, utilization: 0.44 }, storage_mb: { used: 240000, limit: 1000000, utilization: 0.24 }, ai_cost_usd: { used: 1240, limit: null, utilization: null } });
    return apiRequest("/admin/billing/usage");
  },
  async secrets(): Promise<SecretMeta[]> {
    if (useMocks) return (await delay(), mockSecrets);
    return apiRequest<SecretMeta[]>("/admin/secrets");
  },
  async modules(): Promise<Array<{ name: string; boundary: string; depends_on: string[] }>> {
    if (useMocks) return (await delay(), mockModules);
    return apiRequest("/admin/modules");
  },
};
