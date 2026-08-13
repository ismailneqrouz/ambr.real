// Execution OS (Phase 5) wire types.

export interface ExecutionSummary {
  id: string;
  execution_type: string;
  entity_type: string | null;
  entity_id: string | null;
  trigger: string;
  priority: string;
  queue: string;
  status: string;
  progress: number;
  retry_count: number;
  execution_time_ms: number;
  execution_cost_usd: number;
  depends_on: string[];
  workflow_reference: string | null;
  ai_execution_id: string | null;
  created_at: string;
  created_by: string | null;
  version: number;
}

export interface QueueSnapshot {
  queue: string;
  pending: number;
  running: number;
  waiting: number;
  retrying: number;
  failed: number;
  completed: number;
  total: number;
}

export interface AutomationStep {
  execution_type: string;
  inputs: Record<string, unknown>;
  requires_approval: boolean;
  depends_on_previous: boolean;
}

export interface Automation {
  id: string;
  name: string;
  description: string;
  trigger: { kind: string; event_type: string | null; cron: string | null; interval_seconds: number | null };
  condition: Record<string, unknown> | null;
  steps: AutomationStep[];
  enabled: boolean;
  template_key: string | null;
  run_count: number;
}

export interface AutomationTemplate {
  key: string;
  name: string;
  description: string;
  trigger: Record<string, unknown>;
  steps: Array<Record<string, unknown>>;
}

export interface Approval {
  id: string;
  execution_id: string;
  action: string;
  state: string;
  current_step: number;
  steps: Array<{ name: string; required_role: string | null; state: string }>;
  created_at: string;
}

export interface HistoryEntry {
  id: string;
  execution_id: string;
  kind: string;
  timestamp: string;
  actor: string | null;
  data: Record<string, unknown>;
}

export interface OpsMetrics {
  total: number;
  completed: number;
  failed: number;
  success_rate: number;
  failure_rate: number;
  avg_execution_ms: number;
  avg_retries: number;
  total_cost_usd: number;
  avg_cost_usd: number;
  by_status: Record<string, number>;
  by_queue: Record<string, number>;
  by_type: Record<string, number>;
}
