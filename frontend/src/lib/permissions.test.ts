import { describe, expect, it } from "vitest";
import { hasAll, hasAny, hasPermission } from "@/lib/permissions";
import { NAV_ITEMS } from "@/components/navigation";
import { COMMANDS } from "@/lib/commands";

describe("permission helpers", () => {
  const perms = ["can_view_leads", "can_view_intelligence"];

  it("hasPermission: null/undefined required is always allowed", () => {
    expect(hasPermission(perms, null)).toBe(true);
    expect(hasPermission(perms, undefined)).toBe(true);
  });

  it("hasPermission: exact membership", () => {
    expect(hasPermission(perms, "can_view_leads")).toBe(true);
    expect(hasPermission(perms, "can_manage_users")).toBe(false);
  });

  it("hasAny / hasAll", () => {
    expect(hasAny(perms, ["can_manage_users", "can_view_leads"])).toBe(true);
    expect(hasAll(perms, ["can_view_leads", "can_manage_users"])).toBe(false);
    expect(hasAll(perms, ["can_view_leads", "can_view_intelligence"])).toBe(true);
  });
});

describe("permission-aware navigation (Part 4)", () => {
  it("a viewer-like role only sees permitted modules", () => {
    const viewerPerms = ["can_view_leads", "can_view_intelligence", "can_view_companies"];
    const visible = NAV_ITEMS.filter((n) => hasPermission(viewerPerms, n.permission)).map((n) => n.label);
    // Dashboard (null permission) + Sales + Intelligence are visible.
    expect(visible).toContain("Dashboard");
    expect(visible).toContain("Sales");
    expect(visible).toContain("Intelligence");
    // Settings (can_change_settings) and Execution OS (can_view_executions) are hidden.
    expect(visible).not.toContain("Settings");
    expect(visible).not.toContain("Execution OS");
  });

  it("an owner-like role (all permissions) sees every module", () => {
    const all = NAV_ITEMS.map((n) => n.permission).filter(Boolean) as string[];
    const visible = NAV_ITEMS.filter((n) => hasPermission(all, n.permission));
    expect(visible.length).toBe(NAV_ITEMS.length);
  });
});

describe("command palette respects permissions (Part 14)", () => {
  it("hides commands the role cannot run", () => {
    const repPerms = ["can_view_leads", "can_view_companies", "can_view_deals"];
    const runnable = COMMANDS.filter((c) => hasPermission(repPerms, c.permission)).map((c) => c.id);
    expect(runnable).toContain("open-companies");
    expect(runnable).toContain("switch-workspace"); // null permission
    expect(runnable).not.toContain("run-agent"); // needs can_start_executions
    expect(runnable).not.toContain("settings"); // needs can_change_settings
  });
});
