// Frontend SDK (Part 23) — one vocabulary for cross-cutting UI actions, mirroring
// the backend's internal SDK philosophy. Components and services call `sdk.ui.*`
// instead of reaching into providers directly.

import { getToken, getWorkspaceId } from "@/lib/api/client";
import { hasPermission } from "@/lib/permissions";
import { ToastPayload, uiBus } from "@/lib/sdk/bus";

export const sdk = {
  ui: {
    notify(payload: ToastPayload): void {
      uiBus.emit("toast", payload);
    },
    command(): void {
      uiBus.emit("command:open");
    },
    search(query = ""): void {
      uiBus.emit("command:open", query);
    },
    dialog(payload: { title: string; body?: string; onConfirm?: () => void }): void {
      uiBus.emit("dialog", payload);
    },
    workspace(): void {
      uiBus.emit("workspace:switch");
    },
  },
  permissions: {
    // A snapshot helper for imperative checks; components should prefer usePermissions().
    has(permissions: string[], required: string): boolean {
      return hasPermission(permissions, required);
    },
  },
  session: {
    token: () => getToken(),
    workspace: () => getWorkspaceId(),
  },
};
