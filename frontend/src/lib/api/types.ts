// Wire types mirroring the backend schemas. The frontend depends on these
// shapes, never on backend internals.

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user_id: string;
  tenant_id: string;
}

export interface Workspace {
  id: string;
  name: string;
  slug: string;
  organization_id: string | null;
}

export interface User {
  id: string;
  email: string;
  name: string;
  status: string;
  organization_id: string | null;
  workspace_ids: string[];
  role_ids: string[];
}

export interface Me {
  user: User;
  tenant_id: string;
  permissions: string[];
  workspaces: Workspace[];
}

export interface Role {
  id: string;
  name: string;
  description: string;
  permissions: string[];
  is_system: boolean;
}

export interface FeatureState {
  feature: string;
  enabled: boolean;
}

export interface AuditRecord {
  id: string;
  action: string;
  actor_id: string | null;
  timestamp: string;
  target_type: string | null;
  target_id: string | null;
  reason: string | null;
}

export interface AppNotification {
  id: string;
  title: string;
  body: string;
  level: "info" | "success" | "warning" | "error";
  read: boolean;
  created_at: string;
}

export interface Lead {
  id: string;
  name: string;
  company: string;
  stage: string;
  value: number;
  owner: string;
  updated_at: string;
}

export interface AgentSummary {
  id: string;
  name: string;
  type: string;
  status: "idle" | "running" | "error";
  last_run: string;
  executions_today: number;
}
