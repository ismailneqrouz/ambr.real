# AMBR Frontend Shell

Next.js (App Router) + TypeScript + Tailwind CSS. A component-architected shell
that communicates **only** through the API service layer — it never calls the
backend or `fetch` directly from components.

## Structure

```
src/
├── app/
│   ├── layout.tsx              # root layout + AuthProvider
│   ├── page.tsx                # entry router (→ /login or /sales)
│   ├── login/                  # authentication page
│   ├── workspaces/             # workspace selector
│   └── (app)/                  # authenticated shell (sidebar + header)
│       ├── layout.tsx          # auth guard + shell composition
│       ├── sales/  agents/  ai-brain/  automation/
│       └── memory/  knowledge/  analytics/  settings/
├── components/                 # Sidebar, Header, WorkspaceSwitcher, UserMenu,
│                               # NotificationArea, ui primitives, nav config
└── lib/
    ├── api/client.ts           # the ONLY network I/O (token + workspace headers)
    ├── api/services.ts         # typed services (auth, identity, execution, …)
    ├── api/types.ts            # wire types mirroring backend schemas
    ├── auth/context.tsx        # auth + active-workspace provider
    └── mock/data.ts            # realistic mock data (standalone mode)
```

## Data flow

```
Component → typed service (lib/api/services) → client (lib/api/client) → gateway
```

Components import services; services either call the gateway or return mock data
when `NEXT_PUBLIC_AMBR_USE_MOCKS=true` (the default). This mirrors the backend's
internal SDK: one stable vocabulary for the whole app, and a clean switch from
mock to live with no component changes.

## Commands

```bash
npm install
npm run dev         # http://localhost:3000
npm run build       # production build (all routes prerender)
npm run typecheck   # tsc --noEmit
```

## Navigation surfaces

Sales · AI Brain · Agents · Automation · Memory · Knowledge · Analytics ·
Settings. The Agents surface dispatches an external execution through the real
control-plane endpoint (`POST /api/v1/execution/agents`) when mocks are off.
