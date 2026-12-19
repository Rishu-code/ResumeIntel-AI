# ResumeIntel AI — Tasks

Status: Foundation complete (backend and frontend runtime). Public website and dashboard shell built on the frontend. Backend data model and versioned API built (40 models, 17 apps, no analysis engine yet); backend changes are not committed.
Updated: 2026-12-19.
Owner IDs are roles, not people, until the team is set up.
Docs: [PRODUCT_REQUIREMENTS](docs/PRODUCT_REQUIREMENTS.md) · [COMPETITOR_ANALYSIS](docs/COMPETITOR_ANALYSIS.md) · [PROJECT_PLAN](docs/PROJECT_PLAN.md) · [USER_JOURNEYS](docs/USER_JOURNEYS.md) · [FEATURE_REQUIREMENTS](docs/FEATURE_REQUIREMENTS.md) · [SEO_STRATEGY](docs/SEO_STRATEGY.md) · [RISK_ANALYSIS](docs/RISK_ANALYSIS.md)

Status key: `[x]` done · `[~]` partly done · `[ ]` not started · `[!]` blocked

## Foundation — monorepo and runtime skeleton (completed 2026-12-19)

Verified locally on Windows 11 with Docker Desktop, PowerShell, Python 3.12 (uv) and Node 24. Evidence is listed next to each item.

### Repository and tooling
- [x] Monorepo layout as specified (frontend/, backend/, infrastructure/, docs/, scripts/, .github/workflows/, compose files, .env.example, .gitignore, README.md, TASKS.md)
- [x] Frontend lock file (`frontend/package-lock.json`) and backend lock file (`backend/uv.lock`, Python 3.12)
- [x] Linting and formatting: ESLint 10 (flat config, Next.js rules), Prettier with Tailwind class sorting, Ruff lint and format
- [x] CI workflow: backend job with PostgreSQL and Redis services, frontend job, Docker image build job

### Frontend
- [x] Next.js 16.5 App Router, TypeScript, Tailwind CSS 4, shadcn/ui-style primitives, Lucide, TanStack Query, Zustand, React Hook Form, Zod, Recharts installed
- [x] Zod-validated public environment (`frontend/lib/env.ts`)
- [x] Typed API client with versioned base URL, request-ID header, error envelope mapping (`services/api-client.ts`)
- [x] Health feature: TanStack Query polling and status card (`features/system-status/`)
- [x] Error and not-found pages, security headers
- [x] Evidence: `tsc --noEmit`, `eslint .`, `prettier --check`, `vitest` (7 tests), `next build` pass; browser check at http://localhost:3000 shows Running / Ready, PostgreSQL and Redis ok
- [ ] React Hook Form, Zod forms, Recharts charts: installed only, first used in Phase 1 features

### Backend
- [x] Django 5.2 LTS, DRF, drf-spectacular, django-cors-headers, psycopg 3, pgvector, Redis, Celery 5.5, pydantic-settings, WhiteNoise, gunicorn
- [x] Settings split: base, development, test, production (`backend/config/settings/`)
- [x] Environment validation at start-up, with production safety rules (`backend/config/env.py`)
- [x] PostgreSQL connection with health checks; Redis cache and broker
- [x] Celery app with reliability settings; `core.tasks.ping` verified through Redis (non-eager)
- [x] CORS: frontend origins, credentials, `X-Request-ID` allowed and exposed
- [x] Logging: request-ID filter on every record, console handler
- [x] API versioning: `/api/<version>/`, `v1` only, unknown versions return error envelope
- [x] Global error handling: `{error: {code, message, details, request_id}}`, unhandled errors return generic 500
- [x] Health endpoints: `/healthz/`, `/api/v1/health/live/` (no dependencies), `/api/v1/health/ready/` (DB and Redis; 503 when DB is down; degraded when only Redis is down)
- [x] Request-ID middleware (accepts valid client ID, else generates one)
- [x] pgvector extension enabled by migration `core.0001_enable_pgvector` (verified: `vector` row in `pg_extension`)
- [x] AI package skeleton: Gemini chat model and Sentence Transformers factories with lazy imports; LangSmith settings
- [x] Evidence: `ruff check`, `ruff format --check`, `manage.py check`, `pytest` (29 tests) pass against live PostgreSQL 17 + pgvector and Redis 7

### Docker and infrastructure
- [x] `infrastructure/docker/backend.Dockerfile` (dev and prod targets; uv locked install; non-root prod user; health check)
- [x] `infrastructure/docker/frontend.Dockerfile` (dev, builder, prod standalone; non-root)
- [x] `docker-compose.yml` (db, redis, backend, worker, frontend) — validated with `docker compose config`
- [x] `docker-compose.prod.yml` (adds Nginx; gunicorn; standalone frontend) — started, all services healthy, verified through Nginx
- [x] `infrastructure/nginx/nginx.conf` (path routing, proxy headers, request-ID passthrough, security headers)
- [x] Production images built: backend and frontend

### Scripts and documentation
- [x] `scripts/verify.ps1` — six checks; passes on dev stack (6/6) and production stack via Nginx (5/5, CORS skipped where same-origin)
- [x] `docs/ARCHITECTURE.md` with Mermaid diagrams (system context, settings flow, request sequence, frontend data flow, deployment topology)
- [x] `README.md` with Windows PowerShell and Docker instructions and troubleshooting

### Issues found and fixed during verification
- [x] Host PostgreSQL 17 service already listening on 5432 shadowed the Docker database. Compose now publishes the database on **5433**; `.env.example` and README updated. The host service was left running.
- [x] Missing `X-Request-ID` in CORS allowed headers (found by test). Fixed in settings.
- [x] Production worker refused to start because `API_DOCS_ENABLED=true` reached it. The validator worked as designed; the compose worker now sets `API_DOCS_ENABLED=false`.
- [x] Windows PowerShell 5.1 error handling in `verify.ps1` (exception type and consumed error stream). Fixed.
- [x] ESLint FlatCompat bridge incompatible with eslint-config-next 16; switched to native flat configs.

### Deferred (not part of the foundation, by design)
- [ ] AI extra (`uv sync --extra ai`, sentence-transformers pulls PyTorch) not installed or exercised; factories tested only for configuration errors
- [ ] Authentication, domain models, resume features — Phase 1
- [ ] Container-level Celery worker check in a Linux container beyond the production stack ping
- [ ] Load, security and accessibility testing — Phase 1 hardening

## Public website and dashboard shell (completed 2026-12-19, frontend only)

Evidence: `npm run lint`, `npm run typecheck`, `npm run format:check`, `npm test` (21 passed), `npm run build` (all routes listed), production server checked with curl (home 200 with title, description and h1; `/nope` 404; `/robots.txt` and `/sitemap.xml` served; `/dashboard` has `noindex`).

- [x] Design tokens from the brief (primary #4F46E5, secondary #7C3AED, accent #06B6D4, background #F8FAFC, text #0F172A / #64748B, success/warning/error, border #E2E8F0), light default, optional dark mode (`app/globals.css`)
- [x] Inter font, skip link, reduced-motion support, focus-visible rings
- [x] Reusable UI: Button, Card, Form fields, Modal (focus trap, Escape, focus restore), Dropdown, Tabs (roving tabindex), Tooltip, Toast region, Badge, Progress, Skeleton, Empty state, Error state, Breadcrumbs, Theme toggle
- [x] Navbar with mega menu and mobile menu, footer, announcement bar, page shell
- [x] Resume upload (drag-and-drop and button; PDF/DOCX, 5 MB, empty-file checks, error alert). Nothing is sent to a server.
- [x] Score indicator with text band labels (not colour only)
- [x] Homepage sections in the brief's order: hero, upload, interactive sample analysis, features, how it works, ATS demo, heatmap demo, before/after, career intelligence, roles, free tools, pricing (to be announced), FAQ, final CTA
- [x] Public pages: /about, /features (roadmap section), /pricing, /contact, /resume-analyzer and the other tool, example, template, blog and legal pages from `content/pages.ts`; tool pages are marked planned where the analysis is not built
- [x] Login and register pages (`noindex`); forms validate with Zod and say that accounts are not connected yet
- [x] Metadata per page, Open Graph/canonical via `lib/seo.ts`, Organization and FAQ JSON-LD, sitemap.xml, robots.txt
- [x] Dashboard shell: responsive sidebar and mobile drawer, top bar, notifications panel and profile menu (both marked as demo), planned items shown disabled; overview uses labelled synthetic data and the live backend status card
- [x] Component and unit tests (`tests/components.test.tsx`, `tests/env.test.ts`, `tests/api-client.test.ts`)
- [x] Browser check: desktop mega menu opens, Escape closes it and returns focus to its trigger; mobile menu opens; dashboard drawer moves focus in, traps Tab and closes on Escape (fixed: focus did not move into the drawer; mega menu panel was clipped at the left edge, now anchored to the trigger)
- [x] Contrast audit (WCAG 2.1 AA, computed for every text pair in light and dark). Fixed: neutral badge text, warning/success badge tints, form input borders (new `--input-border` token, 3.6:1 light, 3.7:1 dark). Non-text decorative borders (#e2e8f0) intentionally stay below 3:1
- [x] Lighthouse (mobile emulation, production build): home, features, resume-analyzer score performance 98, accessibility 100, best practices 100, SEO 100. Login scores SEO 66 only because the page is intentionally `noindex`
- [x] Mobile layout at 390 px checked for home and dashboard (no horizontal overflow; screenshots reviewed)
- [ ] Legal pages (privacy, terms) need review by a qualified person before launch; they are marked DRAFT
- [ ] Pricing amounts are not set; the page says "to be announced"
- [ ] Customer reviews, partner logos, user counts and success statistics: intentionally absent until real data exists

Deferred to later phases: sign-in and sign-up backend, resume analysis service, contact form delivery, real dashboard data.

## Backend data model and versioned API (completed 2026-12-19, no analysis engine yet)

Evidence (run from `backend/`):
- `DJANGO_ENV=test uv run pytest -q`: 87 passed (29 foundation tests plus new database constraint tests, API behaviour tests and contract tests)
- `uv run ruff check .` and `uv run ruff format --check .`: clean
- `manage.py makemigrations --check`: no changes detected; migrations for all 17 apps applied to a fresh database
- `manage.py check`: no issues
- `manage.py spectacular --validate`: 0 errors, 2 enum-name warnings (see deferred)
- `seed_dev_data` run twice: first run creates the two demo accounts and synthetic content, second run skips them (idempotent)
- `purge_expired_data` dry run: reports, deletes nothing
- Dev server smoke test: `/healthz/` 200; `/api/v1/skills/` returns the envelope; `/api/v1/resumes/` returns 403 envelope when anonymous; `/api/v1/docs/`, `/api/v1/redoc/`, `/api/v1/schema/` 200; unknown `/api/...` paths return the 404 envelope
- Docs generated by `backend/scripts/generate_docs.py` from the live models and schema: `docs/DATABASE_SCHEMA.md`, `docs/ER_DIAGRAM.md` (Mermaid), `docs/API_DOCUMENTATION.md` (125 operations)

Models: 40 domain models in 17 apps (`accounts`, `resumes`, `analysis`, `jobs`, `skills`, `career`, `interviews`, `github_analysis`, `portfolio`, `cover_letters`, `chatbot`, `subscriptions`, `payments`, `blog`, `seo`, `analytics`, `notifications`). The Django built-in models (Group, Permission, ContentType, Session) are not counted.

- [x] UUID primary keys, foreign keys, indexes, unique and partial-unique constraints, check constraints for score and priority ranges, state rules (for example a completed analysis needs `completed_at`), created and updated timestamps
- [x] Append-only `ResumeVersion` and `AuditLog` (updates raise); soft delete for resumes
- [x] Ownership-based querysets for every private resource. A URL lookup of another user's object returns 404. A foreign id in a request body is rejected as invalid (`OwnedPrimaryKeyRelatedField`), so it does not reveal whether the object exists
- [x] Standard success and error envelope, pagination, filtering, search and ordering; per-scope throttling (`/api/v1/` rates in settings)
- [x] Session auth with explicit CSRF check on login; register with password validation; failed login returns the same message for unknown email and wrong password
- [x] Admin: private content (resume text, job descriptions, answers, cover letters, chat messages, feedback text) is excluded from admin forms; audit log and usage records are read-only
- [x] Data retention settings (`DATA_RETENTION`) and `purge_expired_data` (dry run by default)
- [x] Feature flags: GitHub analysis disabled (`FEATURE_GITHUB_ANALYSIS = False`); creating one returns `permission_denied`
- [x] Analysis and job-match endpoints only queue work; no score, issue or recommendation is invented
- [x] Synthetic seed data labelled `[SYNTHETIC]`, development-only (refuses when `DEBUG` is off)

Known gaps and deferred:
- [ ] Resume analysis engine and job-match scoring (queued records are never completed yet)
- [ ] AI chatbot replies (only user messages are stored)
- [ ] Resume file upload and parsing (resume versions take text sections)
- [ ] Billing integration, plan-limit enforcement (usage is recorded, not enforced)
- [ ] GitHub analysis: needs legal sign-off on the consent text before the flag is turned on
- [x] Email verification, password reset, CSRF on register (done in Phase 5)
- [ ] OpenAPI enum-name warnings: `status` and `kind` choice sets collide; add `ENUM_NAME_OVERRIDES` entries
- [ ] Admin changelist test for private-content exclusion is not written yet
- [ ] Not committed or pushed: backend work is in the working tree only

## Phase 5 — Authentication and authorization (completed 2026-12-19, development mode for email and Google)

Evidence (run from `backend/`):
- `DJANGO_ENV=test uv run pytest -q`: 132 passed (includes `tests/test_auth_flows.py`: registration, verification with expiry, tampered and changed-email tokens, login refusal for unverified accounts, lockout, logout, refresh rotation, absolute session expiry, password change revoking other sessions, reset request and confirm, profile, account deletion, data export, cross-user 404, anonymous 403, admin and super admin roles, plan read from subscription, CSRF refusal and acceptance, Google not-configured and bad state, guest analysis quotas and expiry purge)
- `uv run ruff check .`: clean
- `manage.py spectacular --validate`: 0 errors, 3 warnings (the `status` and `kind` enum collisions listed above). The session authenticator is registered for OpenAPI through `SessionAuthenticationScheme`
- Dev server smoke test: csrf 200; register 201 (`email_verified` false, plan free); verify 200; login 200; profile 200; logout 204; profile after logout 403; wrong password 403 `authentication_failed`; unknown email gives the same message; anonymous resumes 403; guest analysis 201 with `guest_token` cookie
- Frontend (from earlier in Phase 5): `npm run typecheck`, `npm run lint`, `npm run format:check` clean; `npx vitest run` 32 tests passed; `npm run build` compiled. `/dashboard` without a session cookie redirects to `/login?next=%2Fdashboard`; `/login`, `/register`, `/forgot-password`, `/reset-password`, `/verify-email` return 200
- Not verified: no browser end-to-end run of the forms; no real Google OAuth round trip

Roles and entitlements:
- Guest (anonymous), Free, Pro, Premium: plan comes from an active `Subscription` (`apps/accounts/entitlements.py`); no subscription means Free
- Administrator and Super Administrator: `User.admin_role`, separate from plan. Super admins can change roles; nobody can change their own role (`self_role_change_forbidden`)
- Django admin: `admin_role` and `email_verified_at` are read-only, so staff cannot promote themselves there

Implemented:
- [x] Register (201, no session until verified), email verification (48h expiry, idempotent, invalidated by an email change), resend verification
- [x] Login with CSRF, generic failure message, per-email lockout after 5 failures for 15 minutes (`login_locked`), DRF auth scope throttle
- [x] Session auth: HttpOnly `sessionid`, 3-day idle timeout (sliding), 30-day absolute limit from login
- [x] Logout, refresh (rotates the session key and CSRF token, does not extend the absolute limit)
- [x] Password reset request (same 202 for known and unknown emails) and confirm (1h expiry); password change revokes other sessions
- [x] Profile GET and PATCH (`/auth/profile/`, alias `/auth/me/`), account deletion with password and confirmation, data export (owner-scoped, no password or session data; throttled 5/hour)
- [x] Google sign-in: state in a signed HttpOnly cookie (10 min), requires Google's `email_verified`; unconfigured returns 503 `provider_not_configured`
- [x] Guest resume analysis: text kept 24h, 3 per guest token per day, 20 per IP hash per day, purged by `purge_expired_data`; the guest only sees their own record
- [x] Frontend: login, register, forgot password, reset password, verify email, Google button, protected `/dashboard/*` (proxy check plus server-side profile fetch), account settings (profile, password, export, delete), sign out

Known gaps and deferred:
- [ ] Google OAuth needs `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` and a redirect URI registered in Google Cloud (`GOOGLE_REDIRECT_URI`, default `http://localhost:8000/api/v1/auth/google/callback/`). Tests mock the token exchange
- [ ] Email is the console backend in development (links are printed to the log). Production needs SMTP (`EMAIL_*`); the settings validator rejects the console backend in production
- [ ] Register reveals whether an email is already registered (validation message). Accepted trade-off for a clear signup error; revisit with rate limits or a "check your email" response
- [ ] Guest quota is best-effort under high concurrency (not a locked counter)
- [ ] The `csrftoken` cookie is readable by JavaScript by design (double-submit header). The frontend and API must share a site: localhost in development; production must serve both behind one domain
- [ ] Guest analysis produces no results yet (no analysis engine); the resume analyzer page is not connected to it
- [ ] Admin role management is API only (`/auth/admin/users/`, `/auth/admin/users/<id>/role/`), no UI
- [ ] No browser end-to-end test of the auth forms yet
- [ ] Not committed or pushed: Phase 5 is in the working tree only

## Phase 0 — Planning and validation

### Documentation
- [x] Draft PRODUCT_REQUIREMENTS.md
- [x] Draft COMPETITOR_ANALYSIS.md (9 of 10 pages read)
- [x] Draft PROJECT_PLAN.md
- [x] Draft USER_JOURNEYS.md
- [x] Draft FEATURE_REQUIREMENTS.md
- [x] Draft SEO_STRATEGY.md
- [x] Draft RISK_ANALYSIS.md
- [x] Create TASKS.md
- [ ] Product owner review and sign-off of all docs
- [ ] Convert [A] assumptions to tested statements or remove them

### Competitor verification
- [!] Read LiveCareer (`livecareer.com/resume/check`) — two fetch timeouts on 2026-12-19. Retry later; do not fill from memory.
- [x] Read 9 other competitor pages (unauthenticated, text and structure only)
- [ ] Logged-in test: Resume Worded, Toptal, Resume.io, Rezi, Novoresume — confirm what is gated
- [ ] Record prices from each pricing page (Rezi Pro $29/mo is reported, not yet confirmed)
- [ ] Mobile and screenshot review of each checker
- [ ] Dated market search for each differentiator (see COMPETITOR_ANALYSIS §7)
- [ ] Resolve Resume.io upload-limit conflict (2 MB vs 10 MB on one page)

### SEO research
- [ ] Keyword research for the families in SEO_STRATEGY §3 (volume, difficulty, intent)
- [ ] SERP review of top ten results for head term and pilot roles
- [ ] Choose two pilot roles (current proposal: software engineer, data analyst)
- [ ] Decide whether role pages give a first score without sign-up (FR-701/FR-702)

### User research
- [ ] Research plan written (goals, screener, script)
- [ ] Recruit 8–10 participants per priority persona (P1–P4)
- [ ] Run interviews and usability sessions for J1 and J2 first
- [ ] Record evidence for each change to USER_JOURNEYS

### Technical decisions
- [ ] Gemini model tier and cost per analysis
- [ ] LangGraph inside Celery workers (proposal: yes)
- [ ] Upload storage: object storage vs database
- [ ] Embedding model and vector dimension for pgvector
- [ ] Auth: Django session vs JWT (proposal: session)
- [ ] Hosting: single VPS with Docker Compose vs managed cloud; cost estimate
- [ ] Choose evaluation harness approach

### Evaluation sets (labelled, two labellers)
- [ ] Parsing set: 50 resumes across mixed templates
- [ ] Bullet impact set: 200 bullets
- [ ] Claim evidence set: 200 claims
- [ ] Resume–job match set: 30 pairs
- [ ] Rewrite safety set: 100 bullets

### Risk and legal
- [ ] Threat model (R-01)
- [ ] Privacy notice and data processing agreement with Gemini provider (R-02)
- [ ] Legal review: GitHub consistency feature (R-12) — gate for Phase 3
- [ ] Legal review: comparison pages and trademark use (R-18)
- [ ] Review of disclaimers and "ATS" wording (R-04, R-05)
- [ ] Decide launch markets (drives privacy requirements)

### Business
- [ ] Decide free-tier limits and pricing model (PROJECT_PLAN §8)
- [ ] Budget and team plan (R-21)

### Phase 0 exit gate
- [ ] All Phase 0 items above closed, or time-boxed with an owner and date
- [ ] MVP scope frozen (FEATURE_REQUIREMENTS §11, phase P1)

## Phase 1 — MVP

### Foundations (M1.1)
- [ ] Repository layout (frontend, backend, ai, infra, docs)
- [ ] Docker Compose: PostgreSQL with pgvector, Redis, Django, Celery, Next.js
- [ ] CI: lint, unit tests, type checks
- [ ] Auth: sign-up, login, password reset (FR-101)
- [ ] Consent notice and record (FR-102)

### Ingestion (M1.2)
- [ ] Upload PDF and DOCX with validation (FR-201)
- [ ] Paste text input (FR-202)
- [ ] Parsing and section extraction (FR-203)
- [ ] Account data export and deletion (FR-103)

### Analysis (M1.3)
- [ ] ATS checks with evidence spans (FR-301)
- [ ] Resume score and category breakdown; versioned formula (FR-302)
- [ ] Determinism tests for rule-based checks
- [ ] Impact analysis (FR-303) and readability checks (FR-304)
- [ ] LangGraph single pipeline with logging rules (FR-801)

### Matching (M1.4)
- [ ] Job description ingest (FR-401)
- [ ] Resume–job match score (FR-402)
- [ ] Keyword gap view (FR-403)

### Rewrites and history (M1.5)
- [ ] Rewrite suggestions with fabrication checks (FR-501)
- [ ] Accept/reject and version creation (FR-502)
- [ ] Version history and score trend (FR-601)
- [ ] Export to DOCX and text (FR-503)
- [ ] AI usage limits and cost tracking (FR-803)

### Public pages (M1.6)
- [ ] Main checker page, server-rendered (FR-701)
- [ ] Two role checker pilot pages
- [ ] Anonymous first score with deletion after 24 h (FR-702)
- [ ] Sitemap, robots, canonical, structured data
- [ ] Lighthouse SEO ≥ 95 on pilot pages

### Hardening (M1.7)
- [ ] Security review and dependency scan
- [ ] Load test: 50 concurrent analyses
- [ ] Accessibility pass (WCAG 2.1 AA)
- [ ] Privacy test: no resume text in logs
- [ ] End-to-end tests for journeys J1–J5

### Beta (M1.8)
- [ ] Private beta with 50–100 users
- [ ] Beta exit metrics reviewed (success metrics in PRODUCT_REQUIREMENTS §13)

## Phase 2 — Advanced analysis
- [ ] Resume Digital Twin (FR-901)
- [ ] Resume Evidence Checker (FR-902)
- [ ] Interactive Resume Heatmap (FR-903)
- [ ] Multi-agent orchestration (FR-906)
- [ ] RAG knowledge base with pgvector (FR-802) and source licensing check
- [ ] Scanned-PDF handling (FR-204), if Phase 1 data shows demand
- [ ] Scale role pages to roles that met the Phase 1 threshold

## Phase 3 — Career intelligence
- [ ] Personalized career roadmaps (FR-904) with link checking
- [ ] Career Improvement Loop (FR-602)
- [ ] GitHub consistency analysis (FR-905) — only after legal sign-off and consent design

## Phase 4 — Coach and scale (not scheduled)
- [ ] Requirements for coach and batch tools (J8)
- [ ] Multi-language decision
- [ ] Partnership channel decision

## Cross-cutting (every phase)
- [ ] Update docs when a decision changes; note date and reason
- [ ] Re-run evaluation sets on every prompt or model change
- [ ] Track cost per analysis
- [ ] Check no resume text in logs or analytics
- [ ] Re-check competitor pages every quarter (dated)
