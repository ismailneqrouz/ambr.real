// Command registry (Part 14). Each command has keywords for fuzzy matching and a
// typed action the palette executes (navigate, or emit a UI-bus event). Commands
// carry an optional permission so the palette hides ones the role can't run.

export type CommandAction =
  | { type: "navigate"; href: string }
  | { type: "emit"; event: string };

export interface Command {
  id: string;
  title: string;
  keywords: string;
  icon: string;
  action: CommandAction;
  permission?: string | null;
}

export const COMMANDS: Command[] = [
  { id: "new-lead", title: "Create Lead", keywords: "new lead add create", icon: "➕", action: { type: "navigate", href: "/sales/leads" }, permission: "can_edit_leads" },
  { id: "open-companies", title: "Open Companies", keywords: "company companies accounts", icon: "🏢", action: { type: "navigate", href: "/sales/companies" }, permission: "can_view_companies" },
  { id: "pipeline", title: "Open Pipeline", keywords: "pipeline deals board", icon: "📊", action: { type: "navigate", href: "/sales/pipeline" }, permission: "can_view_deals" },
  { id: "launch-campaign", title: "Campaigns", keywords: "campaign launch outreach", icon: "📣", action: { type: "navigate", href: "/sales/campaigns" }, permission: "can_view_campaigns" },
  { id: "run-agent", title: "Run an Agent", keywords: "agent ai run execute crewai", icon: "🤖", action: { type: "navigate", href: "/agents/registry" }, permission: "can_start_executions" },
  { id: "executions", title: "View Executions", keywords: "execution runs ai control", icon: "▶️", action: { type: "navigate", href: "/agents/executions" }, permission: "can_view_executions" },
  { id: "queues", title: "Queue Dashboard", keywords: "queue jobs pending", icon: "🗃️", action: { type: "navigate", href: "/automation/queues" }, permission: "can_view_executions" },
  { id: "intelligence", title: "Sales Intelligence", keywords: "intelligence signals scores", icon: "🧬", action: { type: "navigate", href: "/intelligence" }, permission: "can_view_intelligence" },
  { id: "cost", title: "AI Cost Dashboard", keywords: "cost spend budget", icon: "💰", action: { type: "navigate", href: "/agents/cost" }, permission: "can_view_executions" },
  { id: "health", title: "System Health", keywords: "health status monitor", icon: "🩺", action: { type: "navigate", href: "/agents/health" }, permission: "can_view_health" },
  { id: "settings", title: "Open Settings", keywords: "settings config admin", icon: "🔧", action: { type: "navigate", href: "/settings" }, permission: "can_change_settings" },
  { id: "switch-workspace", title: "Switch Workspace", keywords: "workspace switch change", icon: "🔀", action: { type: "emit", event: "workspace:switch" }, permission: null },
];
