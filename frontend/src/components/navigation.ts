// The AMBR primary navigation. Each item maps to a top-level surface of the
// Sales Operating System and declares the permission required to see it — the
// sidebar and command palette hide modules the current role can't access
// (Part 4, permission-aware UI). `permission: null` means always visible.

export interface NavItem {
  label: string;
  href: string;
  icon: string;
  description: string;
  permission: string | null;
  group: "workspace" | "ai" | "admin";
}

export const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", href: "/dashboard", icon: "🏠", description: "Your enterprise home", permission: null, group: "workspace" },
  { label: "Sales", href: "/sales", icon: "📈", description: "Pipeline, leads & deals", permission: "can_view_leads", group: "workspace" },
  { label: "Intelligence", href: "/intelligence", icon: "🧬", description: "Signals, profiles, scores, buying committee", permission: "can_view_intelligence", group: "workspace" },
  { label: "AI Brain", href: "/ai-brain", icon: "🧠", description: "Context & grounded intelligence", permission: "can_access_memory", group: "ai" },
  { label: "AI Control", href: "/agents", icon: "🤖", description: "AI Control Plane — executions, cost, health", permission: "can_view_executions", group: "ai" },
  { label: "Execution OS", href: "/automation", icon: "⚙️", description: "Business Execution OS — queues, automations", permission: "can_view_executions", group: "ai" },
  { label: "Memory", href: "/memory", icon: "🗂️", description: "Durable semantic memory", permission: "can_access_memory", group: "ai" },
  { label: "Knowledge", href: "/knowledge", icon: "📚", description: "Documents & retrieval", permission: "can_view_knowledge", group: "ai" },
  { label: "Analytics", href: "/analytics", icon: "📊", description: "Performance & cost", permission: "can_view_analytics", group: "workspace" },
  { label: "Admin Center", href: "/admin", icon: "🛡️", description: "Health, metrics, billing, secrets, modules", permission: "can_view_platform", group: "admin" },
  { label: "Settings", href: "/settings", icon: "🔧", description: "Config, roles & features", permission: "can_change_settings", group: "admin" },
];
