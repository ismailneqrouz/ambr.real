// Typed Execution OS services — the frontend's view of Phase 5.

import { apiRequest, useMocks } from "@/lib/api/client";
import type {
  Approval,
  Automation,
  AutomationTemplate,
  ExecutionSummary,
  HistoryEntry,
  OpsMetrics,
  QueueSnapshot,
} from "@/lib/api/operations-types";
import {
  mockApprovals,
  mockAutomations,
  mockExecutions,
  mockHistory,
  mockMetrics,
  mockQueues,
  mockTemplates,
} from "@/lib/mock/operations-data";

const delay = (ms = 180) => new Promise((r) => setTimeout(r, ms));
const ws = { workspaceScoped: true } as const;

export const opsExecutionsApi = {
  async list(active = false): Promise<ExecutionSummary[]> {
    if (useMocks) return (await delay(), active ? mockExecutions.filter((e) => !["COMPLETED", "FAILED", "CANCELLED", "ARCHIVED"].includes(e.status)) : mockExecutions);
    return apiRequest<ExecutionSummary[]>(`/operations/executions${active ? "?active=true" : ""}`, ws);
  },
  async history(id: string): Promise<HistoryEntry[]> {
    if (useMocks) return (await delay(), mockHistory[id] ?? []);
    return apiRequest<HistoryEntry[]>(`/operations/executions/${id}/history`, ws);
  },
  async action(id: string, action: "pause" | "resume" | "cancel" | "retry"): Promise<ExecutionSummary> {
    if (useMocks) return (await delay(), { ...mockExecutions.find((e) => e.id === id)!, status: action === "cancel" ? "CANCELLED" : "QUEUED" });
    return apiRequest<ExecutionSummary>(`/operations/executions/${id}/${action}`, { ...ws, method: "POST" });
  },
};

export const opsQueuesApi = {
  async list(): Promise<QueueSnapshot[]> {
    if (useMocks) return (await delay(), mockQueues);
    return apiRequest<QueueSnapshot[]>("/operations/queues", ws);
  },
};

export const opsAutomationsApi = {
  async list(): Promise<Automation[]> {
    if (useMocks) return (await delay(), mockAutomations);
    return apiRequest<Automation[]>("/operations/automations", ws);
  },
  async templates(): Promise<AutomationTemplate[]> {
    if (useMocks) return (await delay(), mockTemplates);
    return apiRequest<AutomationTemplate[]>("/operations/automations/templates", ws);
  },
  async fromTemplate(key: string): Promise<Automation> {
    if (useMocks) return (await delay(), { ...mockAutomations[0], id: `auto_${Date.now()}`, template_key: key });
    return apiRequest<Automation>(`/operations/automations/from-template/${key}`, { ...ws, method: "POST" });
  },
  async setEnabled(id: string, enabled: boolean): Promise<Automation> {
    if (useMocks) return (await delay(), { ...mockAutomations.find((a) => a.id === id)!, enabled });
    return apiRequest<Automation>(`/operations/automations/${id}/enabled?enabled=${enabled}`, { ...ws, method: "POST" });
  },
};

export const opsApprovalsApi = {
  async pending(): Promise<Approval[]> {
    if (useMocks) return (await delay(), mockApprovals);
    return apiRequest<Approval[]>("/operations/approvals/pending", ws);
  },
  async approve(id: string): Promise<Approval> {
    if (useMocks) return (await delay(), { ...mockApprovals[0], state: "granted" });
    return apiRequest<Approval>(`/operations/approvals/${id}/approve`, { ...ws, method: "POST", body: {} });
  },
  async reject(id: string): Promise<Approval> {
    if (useMocks) return (await delay(), { ...mockApprovals[0], state: "rejected" });
    return apiRequest<Approval>(`/operations/approvals/${id}/reject`, { ...ws, method: "POST", body: { reason: "rejected" } });
  },
};

export const opsMetricsApi = {
  async overview(): Promise<OpsMetrics> {
    if (useMocks) return (await delay(), mockMetrics);
    return apiRequest<OpsMetrics>("/operations/metrics", ws);
  },
};
