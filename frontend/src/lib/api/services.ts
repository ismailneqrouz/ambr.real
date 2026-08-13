// Typed API services — the frontend's view of the backend capabilities.
//
// Each function either calls the real gateway (via the client) or returns mock
// data when mocks are enabled. Components import from here and never touch the
// client or fetch directly. This mirrors the backend's internal SDK: one stable
// vocabulary for the whole app.

import { apiRequest, setToken, setWorkspaceId, useMocks } from "@/lib/api/client";
import type {
  AgentSummary,
  AppNotification,
  AuditRecord,
  FeatureState,
  Lead,
  LoginResponse,
  Me,
  Role,
} from "@/lib/api/types";
import {
  mockAgents,
  mockAudit,
  mockFeatures,
  mockLeads,
  mockMe,
  mockNotifications,
  mockRoles,
} from "@/lib/mock/data";

const delay = (ms = 200) => new Promise((r) => setTimeout(r, ms));

export const authService = {
  async login(tenantSlug: string, email: string, password: string): Promise<LoginResponse> {
    if (useMocks) {
      await delay();
      const res: LoginResponse = {
        access_token: "mock-token",
        token_type: "bearer",
        user_id: mockMe.user.id,
        tenant_id: mockMe.tenant_id,
      };
      setToken(res.access_token);
      setWorkspaceId(mockMe.workspaces[0].id);
      return res;
    }
    const res = await apiRequest<LoginResponse>("/auth/login", {
      method: "POST",
      body: { tenant_slug: tenantSlug, email, password },
    });
    setToken(res.access_token);
    return res;
  },

  logout(): void {
    setToken(null);
    setWorkspaceId(null);
  },
};

export const identityService = {
  async me(): Promise<Me> {
    if (useMocks) {
      await delay();
      return mockMe;
    }
    return apiRequest<Me>("/me");
  },

  async roles(): Promise<Role[]> {
    if (useMocks) {
      await delay();
      return mockRoles;
    }
    return apiRequest<Role[]>("/roles");
  },

  selectWorkspace(workspaceId: string): void {
    setWorkspaceId(workspaceId);
  },
};

export const featureService = {
  async list(): Promise<FeatureState[]> {
    if (useMocks) {
      await delay();
      return mockFeatures;
    }
    return apiRequest<FeatureState[]>("/features", { workspaceScoped: true });
  },
};

export const auditService = {
  async list(): Promise<AuditRecord[]> {
    if (useMocks) {
      await delay();
      return mockAudit;
    }
    return apiRequest<AuditRecord[]>("/audit");
  },
};

export const executionService = {
  async executeAgent(agentType: string, inputs: Record<string, unknown>): Promise<string> {
    if (useMocks) {
      await delay(400);
      return `agentexec_mock_${Date.now()}`;
    }
    const res = await apiRequest<{ execution_id: string }>("/execution/agents", {
      method: "POST",
      body: { agent_type: agentType, inputs },
      workspaceScoped: true,
    });
    return res.execution_id;
  },
};

// Domain data that future services (CRM, Agents) will serve. Mocked for now so
// the shell renders; the interface is stable for when the backend endpoints land.
export const salesService = {
  async leads(): Promise<Lead[]> {
    await delay();
    return mockLeads;
  },
};

export const agentsService = {
  async list(): Promise<AgentSummary[]> {
    await delay();
    return mockAgents;
  },
};

export const notificationService = {
  async list(): Promise<AppNotification[]> {
    await delay();
    return mockNotifications;
  },
};
