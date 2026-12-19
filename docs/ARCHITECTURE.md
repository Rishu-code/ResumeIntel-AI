# ResumeIntel AI — Architecture

Status: Foundation phase implemented and verified locally on 2026-12-19. Describes the system as built plus the planned AI pipeline boundary.

Related: [PROJECT_PLAN.md](PROJECT_PLAN.md) · [FEATURE_REQUIREMENTS.md](FEATURE_REQUIREMENTS.md) · [RISK_ANALYSIS.md](RISK_ANALYSIS.md) · [TASKS.md](../TASKS.md)

## 1. System context and containers

```mermaid
flowchart LR
    user([Job seeker<br/>browser])
    subgraph edge["Edge (production)"]
        nginx["Nginx<br/>single entry point"]
    end
    subgraph app["Application"]
        fe["Next.js frontend<br/>App Router, SSR"]
        api["Django REST API<br/>gunicorn, /api/v1"]
        worker["Celery worker<br/>background jobs"]
    end
    subgraph data["Data"]
        pg[("PostgreSQL 17<br/>+ pgvector")]
        redis[("Redis 7<br/>broker, results, cache")]
    end
    subgraph ai["AI services (Phase 1+)"]
        gemini["Gemini API"]
        st["Sentence Transformers<br/>local embeddings"]
        ls["LangSmith<br/>tracing"]
    end

    user -->|HTTPS| nginx
    nginx -->|"/"| fe
    nginx -->|"/api, /admin, /static, /healthz"| api
    user -.->|"dev: direct, CORS"| api
    fe -->|"REST JSON + X-Request-ID"| api
    api --> pg
    api --> redis
    api -->|enqueue tasks| redis
    redis -->|consume tasks| worker
    worker --> pg
    worker --> redis
    worker -.-> gemini
    worker -.-> st
    worker -.-> ls
```

Solid arrows are implemented. Dotted arrows are planned boundaries: the `ai/` package is in place, but no pipeline calls these services yet.

## 2. Monorepo layout

```
resumeintel-ai/                    (repository root)
  frontend/                        Next.js App Router, TypeScript, Tailwind, shadcn/ui
    app/                           routes, layouts, error and not-found pages
    components/ui/                 shadcn primitives (button, card)
    features/                      feature modules (system-status today)
    hooks/  services/  stores/     shared hooks, API clients, Zustand stores
    types/  lib/  public/  tests/
  backend/                         Django project
    config/                        settings (base, development, test, production), urls, celery, env validation
    apps/                          domain apps (health today)
    core/                          shared kernel: errors, request id, logging, pgvector migration, tasks
    ai/                            LLM, embeddings, LangGraph pipelines (lazy imports)
    tests/                         pytest suite
  infrastructure/
    docker/                        backend.Dockerfile, frontend.Dockerfile
    nginx/                         nginx.conf
  docs/                            planning documents and this architecture file
  scripts/                         verify.ps1 (end-to-end health verification)
  .github/workflows/ci.yml         lint, tests, builds
  docker-compose.yml               development stack
  docker-compose.prod.yml          production-like stack behind Nginx
```

## 3. Backend design

### 3.1 Settings and configuration

```mermaid
flowchart TD
    env[".env or process environment"] --> validate["config/env.py<br/>pydantic-settings<br/>typed + validated once"]
    validate -->|"DJANGO_ENV"| choose{settings module}
    choose -->|development| dev["config/settings/development.py"]
    choose -->|test| test["config/settings/test.py"]
    choose -->|production| prod["config/settings/production.py"]
    base["config/settings/base.py<br/>DB, cache, DRF, CORS, Celery, logging"] --> dev
    base --> test
    base --> prod
    validate -.->|"production rules:<br/>strong secret, DEBUG off,<br/>no wildcard hosts, docs off"| prod
```

Invalid configuration stops the process at start-up with a list of every problem, instead of failing on the first request.

### 3.2 Request path

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser (Next.js)
    participant N as Nginx (prod) / CORS (dev)
    participant M as RequestIDMiddleware
    participant V as DRF view (URLPathVersioning)
    participant S as Service (apps/health/services.py)
    participant DB as PostgreSQL
    participant R as Redis

    B->>N: GET /api/v1/health/ready/  (X-Request-ID: client id)
    N->>M: forward (X-Forwarded-Proto, X-Request-ID)
    M->>M: accept valid id or generate one; bind to logging context
    M->>V: dispatch
    V->>V: validate version in path ("v1" allowed)
    V->>S: readiness()
    S->>DB: SELECT 1
    S->>R: PING
    S-->>V: status + checks
    V-->>M: 200 (or 503 when DB is down)
    M-->>B: JSON body + X-Request-ID response header
    note over V,B: Any error returns the envelope<br/>{"error": {code, message, details, request_id}}
```

### 3.3 Error handling

- `core/exceptions.py` replaces DRF's default handler for every API view.
- Known errors (validation, not found, auth, throttling) keep their HTTP status and get a stable `code`.
- Unhandled exceptions are logged with a traceback and returned as a generic `internal_error`. Internal messages never reach the client.
- Every error body includes the request id so a user report can be matched to logs.

### 3.4 Logging

Every log line carries the request id through a `ContextVar` and `RequestIdFilter`. Worker logs use the same format; a task started from a request can be traced by its id when the id is passed along (planned).

### 3.5 Celery

- Broker and result backend: Redis (`CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`).
- Reliability settings: `acks_late`, `reject_on_worker_lost`, `prefetch_multiplier=1`, soft and hard time limits.
- `CELERY_TASK_ALWAYS_EAGER` is on only in tests, so tests run without a worker.
- Windows development uses `--pool=solo` because the default prefork pool is not supported on Windows. Docker (Linux) uses the default pool.

## 4. Data layer

- PostgreSQL 17 with the `vector` extension, enabled by the first `core` migration (`core/migrations/0001_enable_pgvector.py`).
- Connection health checks and `CONN_MAX_AGE=60` to reuse connections.
- Redis serves three roles: Celery broker, Celery result backend, and Django cache (`RedisCache`). Keys are prefixed `resumeintel`.

## 5. Frontend design

```mermaid
flowchart LR
    page["app/page.tsx<br/>(server component)"] --> card["features/system-status<br/>SystemStatusCard (client)"]
    card --> hook["use-system-health.ts<br/>TanStack Query, polls 15 s"]
    hook --> svc["services/health-service.ts"]
    svc --> client["services/api-client.ts<br/>versioned base URL,<br/>X-Request-ID, ApiError"]
    client -->|"fetch, credentials: include"| api[(Django /api/v1)]
    env["lib/env.ts<br/>Zod-validated NEXT_PUBLIC_*"] --> client
    providers["app/providers.tsx<br/>QueryClientProvider"] -.-> hook
    ui["stores/ui-store.ts<br/>Zustand (client-only UI state)"] -.-> card
```

- **Server vs client state:** server data lives in TanStack Query; Zustand holds only client UI state. This keeps caching rules in one place.
- **Public env:** validated with Zod at start-up; invalid values stop the build with a readable message.
- **Rendering:** the home page is statically prerendered; the status card is a client component that polls.
- **Planned libraries:** React Hook Form with Zod resolvers, and Recharts for analysis charts. Both are installed; first used in later phases.

## 6. Deployment topology

### Development (`docker-compose.yml`)

| Service | Image or build | Host port | Notes |
|---|---|---|---|
| db | pgvector/pgvector:pg17 | 5433 | 5433 avoids a local PostgreSQL on 5432 |
| redis | redis:7.4-alpine | 6379 | append-only persistence |
| backend | backend.Dockerfile `dev` | 8000 | runserver, code bind-mounted |
| worker | backend.Dockerfile `dev` | — | Celery, concurrency 2 |
| frontend | frontend.Dockerfile `dev` | 3000 | Next dev server, polling file watch |

### Production-like (`docker-compose.prod.yml`)

```mermaid
flowchart TB
    client([Client]) --> nginx["nginx :8080<br/>routes by path"]
    nginx -->|"/api /admin /static /healthz"| backend["backend<br/>gunicorn :8000<br/>healthcheck /healthz/"]
    nginx -->|"everything else"| frontend["frontend<br/>node server.js :3000<br/>standalone build"]
    backend --> db[("db<br/>pgvector")]
    backend --> redis[("redis")]
    worker["worker<br/>celery"] --> redis
    worker --> db
    backend -. enqueue .-> redis
```

Security defaults in production: `DEBUG` off, API docs off, `SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE` on, `X-Frame-Options: DENY`, `nosniff`, referrer policy, and Nginx hides its version. The configuration is rejected at start-up if the secret key is default, DEBUG is on, or hosts include a wildcard.

## 7. API conventions

- Base path: `/api/<version>/`. Only `v1` is allowed; other versions return a `not_found` error envelope.
- Health endpoints:
  - `GET /healthz/` and `GET /api/v1/health/live/` — process liveness, no dependencies. Always 200 when the process answers.
  - `GET /api/v1/health/ready/` — PostgreSQL and Redis checks. 200 when `ok` or `degraded` (Redis down), 503 when `down` (PostgreSQL down).
- OpenAPI schema: `GET /api/v1/schema/`; Swagger UI at `/api/v1/docs/`. Enabled in development only (`API_DOCS_ENABLED`).
- Errors: `{"error": {"code", "message", "details", "request_id"}}`.
- Request tracing: clients may send `X-Request-ID` (8–128 chars of letters, digits, `.`, `_`, `-`); otherwise the server generates one. It is returned on every response.
- Rate limits: anonymous 100/min, authenticated 1000/min (DRF throttles). Health endpoints are exempt.

## 8. Quality gates

| Gate | Local command | CI job |
|---|---|---|
| Backend lint | `uv run ruff check .` | backend |
| Backend format | `uv run ruff format --check .` | backend |
| Backend tests | `uv run pytest` | backend (with Postgres and Redis services) |
| Frontend lint | `npm run lint` | frontend |
| Frontend types | `npm run typecheck` | frontend |
| Frontend format | `npm run format:check` | frontend |
| Frontend tests | `npm test` | frontend |
| Frontend build | `npm run build` | frontend |
| Docker builds | `docker build --target prod ...` | docker |
| End-to-end health | `.\scripts\verify.ps1` | manual, after startup |

## 9. Open architecture decisions

These were in the Phase 0 list and remain open:

- Gemini model tier and cost per analysis (the default `gemini-2.5-flash` is configuration, not a decision).
- Whether LangGraph runs inside Celery workers (current plan: yes).
- Upload storage: object storage or PostgreSQL (not implemented yet).
- Embedding model and vector dimension. The current default `all-MiniLM-L6-v2` has 384 dimensions; this is not yet bound to a pgvector column.
- Hosting target.

## 10. Known limitations of this foundation

- The AI extra (`uv sync --extra ai`) was not installed in this verification; the factories are tested only for their configuration errors.
- Frontend production image requires `NEXT_PUBLIC_API_BASE_URL` at build time; changing it needs a rebuild.
- Local `runserver` and `celery --pool=solo` are suited to development. Production uses gunicorn and the default Celery pool in Linux containers.
- No authentication or domain models yet; the API currently exposes only health endpoints.
