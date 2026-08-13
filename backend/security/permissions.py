"""The AMBR permission catalog.

Granular, action-level permissions — never just "admin/user". Permissions are
grouped by domain for readability but are flat strings at runtime (that is what
gets stored on roles and checked on the context). System roles are defined here
as the canonical seed set; tenants may extend with custom roles.

Adding a new permission is a one-line change here plus assigning it to the roles
that should hold it. Nothing hardcodes permission checks against role *names* —
always against these permission keys.
"""

from __future__ import annotations

from enum import Enum


class Permission(str, Enum):
    # --- Leads / CRM ---------------------------------------------------------
    VIEW_LEADS = "can_view_leads"
    EDIT_LEADS = "can_edit_leads"
    DELETE_LEADS = "can_delete_leads"

    # --- Campaigns / execution ----------------------------------------------
    LAUNCH_CAMPAIGNS = "can_launch_campaigns"
    EXECUTE_AGENTS = "can_execute_agents"
    MODIFY_PROMPTS = "can_modify_prompts"

    # --- Memory / knowledge --------------------------------------------------
    ACCESS_MEMORY = "can_access_memory"
    WRITE_MEMORY = "can_write_memory"

    # --- Integrations / settings --------------------------------------------
    MANAGE_INTEGRATIONS = "can_manage_integrations"
    VIEW_COSTS = "can_view_costs"
    CHANGE_SETTINGS = "can_change_settings"

    # --- Identity / administration ------------------------------------------
    MANAGE_USERS = "can_manage_users"
    MANAGE_ROLES = "can_manage_roles"
    MANAGE_WORKSPACES = "can_manage_workspaces"
    MANAGE_FEATURE_FLAGS = "can_manage_feature_flags"
    VIEW_AUDIT_LOG = "can_view_audit_log"

    # --- Domain: companies ---------------------------------------------------
    VIEW_COMPANIES = "can_view_companies"
    EDIT_COMPANIES = "can_edit_companies"
    DELETE_COMPANIES = "can_delete_companies"

    # --- Domain: clients / accounts -----------------------------------------
    VIEW_CLIENTS = "can_view_clients"
    EDIT_CLIENTS = "can_edit_clients"
    DELETE_CLIENTS = "can_delete_clients"

    # --- Domain: contacts ----------------------------------------------------
    VIEW_CONTACTS = "can_view_contacts"
    EDIT_CONTACTS = "can_edit_contacts"
    DELETE_CONTACTS = "can_delete_contacts"

    # --- Domain: deals -------------------------------------------------------
    VIEW_DEALS = "can_view_deals"
    EDIT_DEALS = "can_edit_deals"
    DELETE_DEALS = "can_delete_deals"

    # --- Domain: campaigns ---------------------------------------------------
    VIEW_CAMPAIGNS = "can_view_campaigns"
    EDIT_CAMPAIGNS = "can_edit_campaigns"

    # --- Domain: communications ---------------------------------------------
    VIEW_COMMUNICATIONS = "can_view_communications"
    SEND_COMMUNICATIONS = "can_send_communications"

    # --- Domain: meetings ----------------------------------------------------
    VIEW_MEETINGS = "can_view_meetings"
    EDIT_MEETINGS = "can_edit_meetings"

    # --- Domain: tasks -------------------------------------------------------
    VIEW_TASKS = "can_view_tasks"
    EDIT_TASKS = "can_edit_tasks"

    # --- Domain: knowledge / timeline / analytics ---------------------------
    VIEW_KNOWLEDGE = "can_view_knowledge"
    EDIT_KNOWLEDGE = "can_edit_knowledge"
    VIEW_TIMELINE = "can_view_timeline"
    VIEW_ANALYTICS = "can_view_analytics"

    # --- AI Control Plane (Phase 4) -----------------------------------------
    VIEW_EXECUTIONS = "can_view_executions"
    START_EXECUTIONS = "can_start_executions"
    CANCEL_EXECUTIONS = "can_cancel_executions"
    APPROVE_EXECUTIONS = "can_approve_executions"
    MANAGE_AGENTS = "can_manage_agents"
    MANAGE_TOOLS = "can_manage_tools"
    MANAGE_POLICIES = "can_manage_policies"
    VIEW_HEALTH = "can_view_health"

    # --- Execution OS (Phase 5) ---------------------------------------------
    CREATE_EXECUTIONS = "can_create_executions"       # create business executions
    MANAGE_EXECUTIONS = "can_manage_executions"       # pause/resume/cancel/retry/recover
    MANAGE_AUTOMATIONS = "can_manage_automations"     # create/enable automations
    RUN_AUTOMATIONS = "can_run_automations"           # trigger automations manually
    COMPLETE_HUMAN_TASKS = "can_complete_human_tasks"
    VIEW_NOTIFICATIONS = "can_view_notifications"
    MANAGE_SCHEDULES = "can_manage_schedules"

    # --- Sales Intelligence (Phase 6) ---------------------------------------
    VIEW_INTELLIGENCE = "can_view_intelligence"        # read intelligence, scores, graph
    EDIT_INTELLIGENCE = "can_edit_intelligence"        # store/merge validated intelligence
    REQUEST_RESEARCH = "can_request_research"          # queue external research

    # --- Enterprise Platform (Phase 8) --------------------------------------
    VIEW_PLATFORM = "can_view_platform"                # observability: health, metrics, analytics
    MANAGE_PLATFORM = "can_manage_platform"            # background jobs, module ops
    MANAGE_SECRETS = "can_manage_secrets"              # workspace/org secrets
    MANAGE_BILLING = "can_manage_billing"              # plans, subscription, usage
    MANAGE_DATA_PROTECTION = "can_manage_data_protection"  # export / erasure / retention


ALL_PERMISSIONS: frozenset[str] = frozenset(p.value for p in Permission)


# AI Control Plane bundles (Phase 4).
_AI_OPERATE = (
    Permission.VIEW_EXECUTIONS,
    Permission.START_EXECUTIONS,
    Permission.CANCEL_EXECUTIONS,
    Permission.VIEW_HEALTH,
)

# Execution OS bundles (Phase 5).
_EXEC_OS_OPERATE = (
    Permission.CREATE_EXECUTIONS,
    Permission.MANAGE_EXECUTIONS,
    Permission.RUN_AUTOMATIONS,
    Permission.COMPLETE_HUMAN_TASKS,
    Permission.VIEW_NOTIFICATIONS,
)

# Sales Intelligence bundle (Phase 6).
_INTEL_OPERATE = (
    Permission.VIEW_INTELLIGENCE,
    Permission.EDIT_INTELLIGENCE,
    Permission.REQUEST_RESEARCH,
)

# Enterprise Platform admin bundle (Phase 8).
_PLATFORM_ADMIN = (
    Permission.VIEW_PLATFORM,
    Permission.MANAGE_PLATFORM,
    Permission.MANAGE_SECRETS,
    Permission.MANAGE_BILLING,
    Permission.MANAGE_DATA_PROTECTION,
)


# --- Grouped permission bundles (used to compose roles readably) -------------

_SALES_READ = (
    Permission.VIEW_COMPANIES,
    Permission.VIEW_CLIENTS,
    Permission.VIEW_CONTACTS,
    Permission.VIEW_LEADS,
    Permission.VIEW_DEALS,
    Permission.VIEW_CAMPAIGNS,
    Permission.VIEW_COMMUNICATIONS,
    Permission.VIEW_MEETINGS,
    Permission.VIEW_TASKS,
    Permission.VIEW_TIMELINE,
)

_SALES_WRITE = (
    Permission.EDIT_COMPANIES,
    Permission.EDIT_CLIENTS,
    Permission.EDIT_CONTACTS,
    Permission.EDIT_LEADS,
    Permission.EDIT_DEALS,
    Permission.EDIT_CAMPAIGNS,
    Permission.SEND_COMMUNICATIONS,
    Permission.EDIT_MEETINGS,
    Permission.EDIT_TASKS,
)

_SALES_DELETE = (
    Permission.DELETE_COMPANIES,
    Permission.DELETE_CLIENTS,
    Permission.DELETE_CONTACTS,
    Permission.DELETE_LEADS,
    Permission.DELETE_DEALS,
)


def _perms(*permissions: Permission) -> list[str]:
    return [p.value for p in permissions]


# Canonical system roles seeded into every tenant. Names are stable keys; the
# permission *sets* are what matter. `owner` is granted the full catalog.
SYSTEM_ROLES: dict[str, dict] = {
    "owner": {
        "description": "Full control over the tenant.",
        "permissions": sorted(ALL_PERMISSIONS),
    },
    "admin": {
        "description": "Administers users, roles, workspaces, and settings.",
        "permissions": _perms(
            *_SALES_READ,
            *_SALES_WRITE,
            *_SALES_DELETE,
            Permission.LAUNCH_CAMPAIGNS,
            Permission.EXECUTE_AGENTS,
            Permission.MODIFY_PROMPTS,
            Permission.ACCESS_MEMORY,
            Permission.WRITE_MEMORY,
            Permission.VIEW_KNOWLEDGE,
            Permission.EDIT_KNOWLEDGE,
            Permission.VIEW_ANALYTICS,
            *_AI_OPERATE,
            *_EXEC_OS_OPERATE,
            *_INTEL_OPERATE,
            *_PLATFORM_ADMIN,
            Permission.APPROVE_EXECUTIONS,
            Permission.MANAGE_AUTOMATIONS,
            Permission.MANAGE_SCHEDULES,
            Permission.MANAGE_AGENTS,
            Permission.MANAGE_TOOLS,
            Permission.MANAGE_POLICIES,
            Permission.MANAGE_INTEGRATIONS,
            Permission.VIEW_COSTS,
            Permission.CHANGE_SETTINGS,
            Permission.MANAGE_USERS,
            Permission.MANAGE_ROLES,
            Permission.MANAGE_WORKSPACES,
            Permission.MANAGE_FEATURE_FLAGS,
            Permission.VIEW_AUDIT_LOG,
        ),
    },
    "sales_manager": {
        "description": "Runs campaigns and agents, manages the sales team's data.",
        "permissions": _perms(
            *_SALES_READ,
            *_SALES_WRITE,
            *_SALES_DELETE,
            Permission.LAUNCH_CAMPAIGNS,
            Permission.EXECUTE_AGENTS,
            Permission.MODIFY_PROMPTS,
            Permission.ACCESS_MEMORY,
            Permission.WRITE_MEMORY,
            Permission.VIEW_KNOWLEDGE,
            Permission.EDIT_KNOWLEDGE,
            Permission.VIEW_ANALYTICS,
            *_AI_OPERATE,
            *_EXEC_OS_OPERATE,
            *_INTEL_OPERATE,
            Permission.APPROVE_EXECUTIONS,
            Permission.MANAGE_AUTOMATIONS,
            Permission.MANAGE_SCHEDULES,
            Permission.VIEW_COSTS,
        ),
    },
    "sales_rep": {
        "description": "Works the full sales surface and executes approved agents.",
        "permissions": _perms(
            *_SALES_READ,
            *_SALES_WRITE,
            Permission.EXECUTE_AGENTS,
            Permission.VIEW_EXECUTIONS,
            Permission.START_EXECUTIONS,
            Permission.VIEW_HEALTH,
            Permission.CREATE_EXECUTIONS,
            Permission.COMPLETE_HUMAN_TASKS,
            Permission.VIEW_NOTIFICATIONS,
            Permission.RUN_AUTOMATIONS,
            Permission.VIEW_INTELLIGENCE,
            Permission.REQUEST_RESEARCH,
            Permission.ACCESS_MEMORY,
            Permission.VIEW_KNOWLEDGE,
        ),
    },
    "analyst": {
        "description": "Read-only analytics, timeline, and cost visibility.",
        "permissions": _perms(
            *_SALES_READ,
            Permission.ACCESS_MEMORY,
            Permission.VIEW_KNOWLEDGE,
            Permission.VIEW_ANALYTICS,
            Permission.VIEW_INTELLIGENCE,
            Permission.VIEW_COSTS,
        ),
    },
    "viewer": {
        "description": "Read-only access to the sales surface.",
        "permissions": _perms(*_SALES_READ, Permission.VIEW_INTELLIGENCE),
    },
}
