// AI Control Plane wire types — mirror the Phase 4 backend responses.

export interface AgentDef {
  id: string;
  name: string;
  version: string;
  provider: string;
  workflow_name: string;
  description: string;
  capabilities: string[];
  required_context: string[];
  allowed_tools: string[];
  required_permissions: string[];
  memory_access: string;
  priority: number;
  health: string;
  status: string;
  tags: string[];
  requires_approval: boolean;
}

export interface ToolDef {
  id: string;
  name: string;
  provider: string;
  version: string;
  authentication: string;
  scopes: string[];
  rate_limit_per_minute: number;
  health: string;
  latency_ms_p95: number;
  status: string;
  unit_cost_usd: number;
}

export interface ExecutionSummary {
  id: string;
  agent_name: string;
  status: string;
  workflow_id: string | null;
  priority: number;
  queue: string;
  retries: number;
  duration_ms: number;
  cost_usd: number;
  tokens: number;
  confidence: number;
  created_at: string;
  lead_id: string | null;
  requires_approval: boolean;
}

export interface CostSummary {
  daily_usd: number;
  monthly_usd: number;
  total_usd: number;
  daily_budget_usd: number;
  remaining_daily_usd: number;
  forecast_month_usd: number;
  by_agent: Record<string, number>;
  by_dimension: Record<string, number>;
}

export interface HealthDependency {
  name: string;
  state: string;
  latency_ms: number;
  detail: string;
  updated_at: string;
}

export interface HealthOverview {
  overall: string;
  dependencies: HealthDependency[];
}

export interface Approval {
  id: string;
  execution_id: string;
  action: string;
  reason: string;
  state: string;
  requested_by: string | null;
  created_at: string;
}

export interface RealtimeEvent {
  type: string;
  timestamp: string;
  payload: Record<string, unknown>;
}
