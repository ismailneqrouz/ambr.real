// The API client layer.
//
// This is the ONLY module that performs network I/O. Components and pages never
// call fetch directly — they go through the typed services in `services.ts`,
// which use this client. Auth token and active workspace are attached here to
// every request as the backend gateway expects (Bearer token + X-Workspace-ID).

const TOKEN_KEY = "ambr.token";
const WORKSPACE_KEY = "ambr.workspace";

export const useMocks =
  process.env.NEXT_PUBLIC_AMBR_USE_MOCKS === "true" ||
  process.env.NEXT_PUBLIC_AMBR_USE_MOCKS === undefined;

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) window.localStorage.setItem(TOKEN_KEY, token);
  else window.localStorage.removeItem(TOKEN_KEY);
}

export function getWorkspaceId(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(WORKSPACE_KEY);
}

export function setWorkspaceId(id: string | null): void {
  if (typeof window === "undefined") return;
  if (id) window.localStorage.setItem(WORKSPACE_KEY, id);
  else window.localStorage.removeItem(WORKSPACE_KEY);
}

export class ApiError extends Error {
  code: string;
  status: number;
  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  /**
   * Deprecated / no-op. The active workspace is now attached to EVERY request
   * automatically (see below). Kept so existing call sites that pass it still
   * type-check; it no longer gates the header.
   */
  workspaceScoped?: boolean;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body } = options;

  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  // Attach the active workspace to every request when one is selected. Endpoints
  // that are not workspace-scoped ignore it; workspace-scoped endpoints require
  // it (the backend rejects them otherwise). Attaching it unconditionally means
  // no call site can forget it.
  const ws = getWorkspaceId();
  if (ws) headers["X-Workspace-ID"] = ws;

  const res = await fetch(`/api/v1${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (res.status === 204) return undefined as T;

  const text = await res.text();
  const json = text ? JSON.parse(text) : null;

  if (!res.ok) {
    const err = json?.error ?? { code: "unknown", message: res.statusText };
    throw new ApiError(res.status, err.code, err.message);
  }
  return json as T;
}
