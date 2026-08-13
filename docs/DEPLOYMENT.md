# Deployment guide

AMBR runs as a single backend image (FastAPI) + a frontend image (Next.js), plus
the datastores it binds in `external` mode. One image per service, all config via
environment variables.

## Local (mock mode — zero infra)

```bash
# Backend (in-memory, pure stdlib kernel)
py -m pip install -r backend/requirements.txt
py -m uvicorn backend.api.app:app --reload          # :8000

# Frontend (mock data by default)
cd frontend && npm install && npm run dev             # :3000
```

## Docker Compose (backend + frontend + datastores)

```bash
cp backend/.env.example .env         # edit AMBR_JWT_SECRET etc.
docker compose up --build
```

Runs the backend (`AMBR_STORAGE_MODE=memory` by default), the frontend (pointed at
the backend, mocks off), and Postgres/Redis/Neo4j as the future adapter targets.

## Kubernetes

`deploy/k8s/ambr-backend.yaml` — Deployment (3 replicas, non-root, resource
limits), Service, and an HPA (3→30 at 65% CPU). Liveness on `/healthz`, readiness
on `/api/v1/ready`. Secrets come from a K8s `Secret` (`ambr-secrets`), never the
image.

## Environments

See `deploy/env/README.md` for the dev / staging / production / enterprise matrix.
The only variables that change behaviour materially are `AMBR_STORAGE_MODE` and
`AMBR_EVENT_BUS_MODE` (`memory` → `external`).

## Promoting from in-memory to production datastores

1. Implement the adapters in `backend/repositories/adapters/` (Postgres/Neo4j/
   vector/Redis/object) and the durable bus in `backend/events/brokers.py`.
2. Bind them in `backend/bootstrap.py` under `storage_mode == "external"`.
3. Set `AMBR_STORAGE_MODE=external` + `AMBR_EVENT_BUS_MODE=external`.

No service, SDK, or API code changes — the interfaces are unchanged. Selecting
`external` before an adapter exists fails loudly at boot (by design).

## Observability wiring

- Prometheus scrapes `GET /metrics` (unauthenticated, network-restricted).
- Liveness `GET /healthz`; readiness `GET /api/v1/ready`.
- Traces: every response carries `X-Trace-ID` (the correlation id). Swap the
  in-memory span collector for an OTLP exporter to ship to Tempo/Jaeger/Datadog.
- OpenAPI: FastAPI serves `/docs` (Swagger UI) and `/openapi.json`.

## CI/CD

`.github/workflows/ci.yml`: lint → typecheck → test → build → dependency scan for
both backend and frontend; image build on `main`. Wire the deploy/rollback stage
to your platform (Argo/Flux/Helm) — the images and manifests are ready.
