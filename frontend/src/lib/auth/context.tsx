"use client";

// Auth + session context for the frontend.
//
// Holds the current user (Me), the active workspace, and exposes login/logout
// and workspace switching. All data flows through the API services — this
// provider never talks to the network directly beyond calling them.

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { authService, identityService } from "@/lib/api/services";
import { getToken, getWorkspaceId, setWorkspaceId } from "@/lib/api/client";
import type { Me, Workspace } from "@/lib/api/types";

interface AuthState {
  me: Me | null;
  loading: boolean;
  activeWorkspace: Workspace | null;
  login: (tenantSlug: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  selectWorkspace: (workspaceId: string) => void;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);
  const [workspaceId, setWorkspaceIdState] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!getToken()) {
      setMe(null);
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      // Call /me to retrieve the actor and their accessible workspaces. This runs
      // after login (login() awaits refresh()), so the active workspace is
      // selected and persisted before any workspace-scoped request is made.
      const data = await identityService.me();
      setMe(data);

      // Auto-select the active workspace: keep the stored one only if the user is
      // still a member of it (guards against a workspace id left in localStorage
      // by a previous account, which would otherwise make every scoped call 403).
      // Otherwise fall back to the user's first workspace.
      const stored = getWorkspaceId();
      const isMember = data.workspaces.some((w) => w.id === stored);
      const current = (isMember ? stored : data.workspaces[0]?.id) ?? null;
      setWorkspaceId(current); // persists to localStorage (or clears if null)
      setWorkspaceIdState(current);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const login = useCallback(
    async (tenantSlug: string, email: string, password: string) => {
      await authService.login(tenantSlug, email, password);
      await refresh();
    },
    [refresh],
  );

  const logout = useCallback(() => {
    authService.logout();
    setMe(null);
    setWorkspaceIdState(null);
  }, []);

  const selectWorkspace = useCallback((id: string) => {
    identityService.selectWorkspace(id);
    setWorkspaceIdState(id);
  }, []);

  const activeWorkspace = useMemo(
    () => me?.workspaces.find((w) => w.id === workspaceId) ?? me?.workspaces[0] ?? null,
    [me, workspaceId],
  );

  const value: AuthState = {
    me,
    loading,
    activeWorkspace,
    login,
    logout,
    selectWorkspace,
    refresh,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
