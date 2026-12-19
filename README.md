# ResumeIntel AI

**Analyze. Optimize. Upskill. Get Hired.**

A production-oriented platform for resume analysis, ATS-style scoring, job matching, and career guidance. This repository currently contains the **foundation**: a working monorepo with a Next.js frontend, a Django API, background workers, PostgreSQL with pgvector, Redis, Docker, and health checks. Resume features are built in later phases.

- Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Product and plan: [docs/PRODUCT_REQUIREMENTS.md](docs/PRODUCT_REQUIREMENTS.md), [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md)
- Task list: [TASKS.md](TASKS.md)

## Contents

1. [Repository layout](#repository-layout)
2. [Prerequisites (Windows)](#prerequisites-windows)
3. [Run locally with PowerShell](#run-locally-with-powershell)
4. [Run with Docker](#run-with-docker)
5. [Verify the stack](#verify-the-stack)
6. [Tests and quality checks](#tests-and-quality-checks)
7. [Configuration](#configuration)
8. [Troubleshooting](#troubleshooting)

## Repository layout

```
frontend/             Next.js (App Router), TypeScript, Tailwind, shadcn/ui, TanStack Query, Zustand
backend/              Django, DRF, Celery, drf-spectacular, pydantic settings, AI package
infrastructure/       Dockerfiles and Nginx configuration
docs/                 Planning and architecture documents
scripts/verify.ps1    End-to-end health verification (PowerShell)
.github/workflows/    CI: backend and frontend checks, Docker builds
docker-compose.yml    Development stack
docker-compose.prod.yml  Production-like stack behind Nginx
.env.example          Backend and Docker variables (copy to .env)
```

## Prerequisites (Windows)

| Tool | Version used for verification | Install |
|---|---|---|
| Node.js | 24 LTS (needs 20.9+) | https://nodejs.org or `winget install OpenJS.NodeJS.LTS` |
| uv (Python manager) | 0.12.19 | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| Python | 3.12 (installed by uv) | `uv python install 3.12` |
| Docker Desktop | 4.x with Compose v2 | https://www.docker.com/products/docker-desktop |

Python 3.12 is pinned because Django 5.2 LTS supports Python 3.10–3.13 and Python 3.14 is newer than the pinned Django release line.

Allow local PowerShell scripts once (current user only):

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Run locally with PowerShell

Run these commands from the repository root in PowerShell. Use four terminals, or start Docker only for the data services.

### 1. Start PostgreSQL and Redis

```powershell
docker compose up -d db redis
docker compose ps
```

Both services should show `healthy`. PostgreSQL is published on host port **5433** (not 5432), because a PostgreSQL install on the host often already uses 5432.

### 2. Configure the environment

```powershell
Copy-Item .env.example .env
Copy-Item frontend\.env.example frontend\.env.local
```

Edit `.env` and replace `DJANGO_SECRET_KEY` with a long random value (at least 50 characters). The defaults already match the Compose database (`POSTGRES_PORT=5433`).

### 3. Backend API

```powershell
cd backend
uv sync --group dev
uv run python manage.py migrate
uv run python manage.py runserver 127.0.0.1:8000
```

Migrations enable the `vector` extension in PostgreSQL and create Django's tables. The API is then at http://127.0.0.1:8000/api/v1/health/live/ and the OpenAPI docs at http://127.0.0.1:8000/api/v1/docs/.

### 4. Celery worker (second terminal)

```powershell
cd backend
uv run celery -A config worker --loglevel=info --pool=solo
```

On Windows, use `--pool=solo`. The default prefork pool is not supported there. In Docker (Linux) the default pool is used.

### 5. Frontend (third terminal)

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. The status card should show **Running** and **Ready**, with PostgreSQL and Redis latencies.

### 6. Verify

With the stack running, from the repository root:

```powershell
.\scripts\verify.ps1
```

All six checks should pass. See [Verify the stack](#verify-the-stack).

## Run with Docker

### Development stack

```powershell
docker compose up --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000/api/v1/health/ready/ |
| API docs (dev only) | http://localhost:8000/api/v1/docs/ |
| PostgreSQL (host) | localhost:5433 |
| Redis (host) | localhost:6379 |

The backend container runs migrations on start-up, then `runserver`. Code is bind-mounted, so edits reload automatically. Stop with `Ctrl+C`, or `docker compose down` (keeps data) / `docker compose down -v` (deletes the database volume).

Then run the checks:

```powershell
.\scripts\verify.ps1
```

### Production-like stack

```powershell
Copy-Item .env.example .env    # then set real values for secrets
# In .env set: DJANGO_ENV=production, DJANGO_DEBUG=false, a strong DJANGO_SECRET_KEY,
# DJANGO_ALLOWED_HOSTS=<your hostname>, API_DOCS_ENABLED=false
docker compose -f docker-compose.prod.yml up --build -d
.\scripts\verify.ps1 -ApiBase http://localhost:8080 -FrontendUrl http://localhost:8080
docker compose -f docker-compose.prod.yml down
```

Everything is served through Nginx on http://localhost:8080. Nginx routes `/api`, `/admin`, `/static`, and `/healthz` to Django, and everything else to Next.js. Production images are built from the `prod` targets: gunicorn for the API, the Next.js standalone server, and a non-root user.

`NEXT_PUBLIC_*` values are compiled into the frontend bundle. To change the public API URL, set `NEXT_PUBLIC_API_BASE_URL` in `.env` and rebuild with `--build`.

## Verify the stack

`scripts/verify.ps1` checks:

| Check | Expected |
|---|---|
| Backend liveness (`/healthz/`, `/api/v1/health/live/`) | 200, `status: ok` |
| Backend readiness (`/api/v1/health/ready/`) | 200, `status: ok` when PostgreSQL and Redis answer |
| API error envelope (`/api/v9/...`) | 404 with `error.code = not_found` |
| CORS (dev only, cross-origin) | `Access-Control-Allow-Origin` equals the frontend origin |
| Frontend home page | 200 |

Parameters: `-ApiBase`, `-FrontendUrl`, and `-SkipFrontend`. Exit code 0 means every check passed.

Manual checks:

```powershell
curl.exe -s http://localhost:8000/api/v1/health/ready/
curl.exe -s -i http://localhost:8000/healthz/ -H "X-Request-ID: my-test-id-0001" | Select-String X-Request-ID
```

The `X-Request-ID` header you send is echoed back, and it appears in error responses and log lines.

## Tests and quality checks

Backend (requires PostgreSQL and Redis running):

```powershell
cd backend
uv run ruff check .
uv run ruff format --check .
uv run python manage.py check
uv run pytest -q
```

Frontend:

```powershell
cd frontend
npm run lint
npm run typecheck
npm run format:check
npm test
npm run build
```

Formatting fixes: `uv run ruff format .` in `backend/`, `npm run format` in `frontend/`.

CI (`.github/workflows/ci.yml`) runs the same checks, with PostgreSQL and Redis as services, and builds both production images.

## Configuration

Backend variables are validated at start-up by `backend/config/env.py`. Invalid values stop the process with a list of every problem. In production, the process also refuses to start with a default secret key, `DJANGO_DEBUG=true`, wildcard hosts, or API docs enabled.

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_ENV` | `development` | `development`, `test`, or `production` |
| `DJANGO_SECRET_KEY` | dev placeholder | Required and strong in production |
| `DJANGO_DEBUG` | `false` | Set `true` only for development |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,backend` | Comma-separated |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:3000,...` | Frontend origins |
| `POSTGRES_*` | `resumeintel` / `localhost` / `5432` | Set `POSTGRES_PORT=5433` for the Compose database |
| `REDIS_URL` | `redis://localhost:6379/0` | Broker, results, cache |
| `API_DOCS_ENABLED` | `false` | Swagger UI and OpenAPI schema |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | empty, `gemini-2.5-flash` | AI features (later phase) |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY` | `false`, empty | Optional tracing |

Frontend variables (`frontend/.env.local`), validated by `frontend/lib/env.ts`:

| Variable | Default |
|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000` |
| `NEXT_PUBLIC_APP_NAME` | `ResumeIntel AI` |
| `NEXT_PUBLIC_API_VERSION` | `v1` |

Never commit `.env` or `frontend/.env.local`. They are listed in `.gitignore`.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `password authentication failed for user "resumeintel"` | Another PostgreSQL is answering on the port. Check `POSTGRES_PORT`: the Compose database is on **5433**. Run `netstat -ano \| findstr :5432` to see what listens on 5432. |
| `Cannot connect to the Docker daemon` | Start Docker Desktop and wait for it to report "running". |
| Celery worker exits on Windows | Use `--pool=solo`. |
| `running scripts is disabled on this system` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| Frontend status shows "Unreachable" | Backend is not running, or `NEXT_PUBLIC_API_BASE_URL` in `frontend/.env.local` is wrong. The Next.js server must be restarted after changing `.env.local`. |
| Readiness returns `degraded` | Redis is down: `docker compose up -d redis`. |
| Readiness returns 503 (`down`) | PostgreSQL is down: `docker compose up -d db`. |
| Production container exits at start | Configuration rejected by the validator. Read the message in `docker compose -f docker-compose.prod.yml logs <service>`. |
| Next.js dev server stops responding after file changes | Turbopack is re-compiling; wait a few seconds or restart `npm run dev`. |
