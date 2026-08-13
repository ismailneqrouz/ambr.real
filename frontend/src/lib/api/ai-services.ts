// Typed AI Control Plane services — the frontend's view of Phase 4.
// Components import from here; they never call the client or fetch directly.

import { apiRequest, getToken, getWorkspaceId, useMocks } from "@/lib/api/client";
import type {
  AgentDef,
  Approval,
  CostSummary,
  ExecutionSummary,
  HealthOverview,
  RealtimeEvent,
  ToolDef,
} from "@/lib/api/ai-types";
import {
  mockAgents,
  mockApprovals,
  mockCost,
  mockExecutions,
  mockHealth,
  mockTools,
} from "@/lib/mock/ai-data";

const delay = (ms = 180) => new Promise((r) => setTimeout(r, ms));
const ws = { workspaceScoped: true } as const;

export const aiAgentsApi = {
  async list(): Promise<AgentDef[]> {
    if (useMocks) return (await delay(), mockAgents);
    return apiRequest<AgentDef[]>("/ai/agents", ws);
  },
};

export const aiToolsApi = {
  async list(): Promise<ToolDef[]> {
    if (useMocks) return (await delay(), mockTools);
    return apiRequest<ToolDef[]>("/ai/tools", ws);
  },
};

export const aiExecutionsApi = {
  async list(active = false): Promise<ExecutionSummary[]> {
    if (useMocks) return (await delay(), active ? mockExecutions.filter((e) => ["RUNNING", "QUEUED", "WAITING"].includes(e.status)) : mockExecutions);
    return apiRequest<ExecutionSummary[]>(`/ai/executions${active ? "?active=true" : ""}`, ws);
  },
  async get(id: string): Promise<ExecutionSummary> {
    if (useMocks) return (await delay(), mockExecutions.find((e) => e.id === id)!);
    return apiRequest<ExecutionSummary>(`/ai/executions/${id}`, ws);
  },
  async cancel(id: string): Promise<ExecutionSummary> {
    if (useMocks) return (await delay(), { ...mockExecutions.find((e) => e.id === id)!, status: "CANCELLED" });
    return apiRequest<ExecutionSummary>(`/ai/executions/${id}/cancel`, { ...ws, method: "POST" });
  },
};

export const aiCostApi = {
  async summary(): Promise<CostSummary> {
    if (useMocks) return (await delay(), mockCost);
    return apiRequest<CostSummary>("/ai/cost", ws);
  },
};

export const aiHealthApi = {
  async overview(): Promise<HealthOverview> {
    if (useMocks) return (await delay(), mockHealth);
    return apiRequest<HealthOverview>("/ai/health", ws);
  },
};

export const aiApprovalsApi = {
  async pending(): Promise<Approval[]> {
    if (useMocks) return (await delay(), mockApprovals);
    return apiRequest<Approval[]>("/ai/approvals/pending", ws);
  },
  async grant(id: string): Promise<Approval> {
    if (useMocks) return (await delay(), { ...mockApprovals[0], state: "granted" });
    return apiRequest<Approval>(`/ai/approvals/${id}/grant`, { ...ws, method: "POST" });
  },
  async reject(id: string): Promise<Approval> {
    if (useMocks) return (await delay(), { ...mockApprovals[0], state: "rejected" });
    return apiRequest<Approval>(`/ai/approvals/${id}/reject`, { ...ws, method: "POST", body: { reason: "rejected" } });
  },
};

// Realtime: opens a WebSocket to the control plane (live mode). In mocks mode it
// emits a small stream of synthetic events so the activity feed animates.
export function openRealtime(onEvent: (e: RealtimeEvent) => void): () => void {
  if (useMocks) {
    const samples: RealtimeEvent[] = [
      { type: "ai.execution.started", timestamp: new Date().toISOString(), payload: { agent: "Company Research Agent" } },
      { type: "ai.workflow.started", timestamp: new Date().toISOString(), payload: {} },
      { type: "ai.execution.completed", timestamp: new Date().toISOString(), payload: { agent: "Company Research Agent" } },
      { type: "ai.approval.requested", timestamp: new Date().toISOString(), payload: { action: "send_email" } },
      { type: "ai.cost.updated", timestamp: new Date().toISOString(), payload: { amount_usd: 0.021 } },
    ];
    let i = 0;
    const timer = setInterval(() => {
      onEvent({ ...samples[i % samples.length], timestamp: new Date().toISOString() });
      i += 1;
    }, 2500);
    return () => clearInterval(timer);
  }

  const token = getToken();
  const workspace = getWorkspaceId();
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  const url = `${proto}://${window.location.host}/api/v1/ai/realtime/ws?token=${token}&workspace_id=${workspace}`;
  const socket = new WebSocket(url);
  socket.onmessage = (ev) => {
    try {
      onEvent(JSON.parse(ev.data));
    } catch {
      /* ignore malformed frames */
    }
  };
  return () => socket.close();
}
