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
- [x] OpenAPI enum-name warnings: `status` choice sets now have named overrides (`ResumeAnalysisStatusEnum`, `JobMatchStatusEnum`), and the optimizer list has its own operation ID. `spectacular` reports no warnings.
- [x] Admin changelist and change pages hide private content: `tests/test_admin_private_content.py` (5 tests).
- [x] Backend work is committed and pushed (earlier note was stale).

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
- [x] Phase 5 is committed and pushed (earlier note was stale).

## Resume upload and parsing (completed 2026-12-19, OCR not enabled)

Evidence:
- Backend `DJANGO_ENV=test uv run pytest -q`: 184 passed. `tests/test_resume_parsing.py` (31) runs the parser on synthetic PDF, DOCX and TXT files in `backend/tests/fixtures/resumes/`. `tests/test_resume_upload_api.py` (21) runs the upload-to-preview workflow through the API.
- `ruff check .` and `ruff format --check .`: clean. `makemigrations --check`: no changes. `manage.py spectacular --validate`: 0 errors, 2 warnings (the older `status` and `kind` enum collisions in other apps).
- Frontend: `npx vitest run` 66 passed (includes `tests/resumes-api.test.ts` and `tests/resumes-ui.test.tsx`). `npm run typecheck`, `npm run lint`, `npm run format:check` and `npm run build` pass. The build lists `/dashboard/resumes` and `/dashboard/resumes/[id]`.
- Live check against the dev server (eager Celery, dev database, real session login and CSRF): a synthetic single-column PDF was uploaded (202), the job reached `succeeded`, and the preview returned the email and name from the file with one version listed. A scanned PDF failed with `scanned_document`. An encrypted PDF failed with `password_protected`. A PNG renamed to .pdf got 415 `unsupported_format`. Preview of the failed resume returned 409 `not_parsed`. DELETE returned 204, the deleted resume returned 404, and the stored original was removed from disk.

Implemented:
- [x] Endpoints: `POST /resumes/upload/`, `GET /resumes/`, `GET /resumes/{id}/`, `POST /resumes/{id}/parse/`, `GET /resumes/{id}/preview/`, `GET /resumes/{id}/versions/`, `DELETE /resumes/{id}/`, and `GET /resume-parse-jobs/{id}/` for job status and progress.
- [x] Validation: extension, declared Content-Type, size (5 MB default, checked before the file is read), and the file's own signature (`%PDF-`, zip header, no NUL bytes in text). Display names are reduced to a safe string; the stored name is generated by the server.
- [x] Private storage outside the static and media roots, owner-only permissions where available, SHA-256 checked before each parse.
- [x] Celery task `resumes.parse_resume_job` claims the job with a conditional update, so a repeated delivery does nothing. Parsing starts after the commit. A broker outage marks the job `queue_unavailable`.
- [x] Extraction keeps page numbers and bounding boxes for PDF. DOCX has no page positions, so none are invented. TXT is split into paragraphs.
- [x] Section detection for summary, objective, experience, education, skills, soft skills, projects, certifications, achievements and languages. Unknown all-caps headings become "other" sections.
- [x] Structured output validated by pydantic (`schemas.py`). Every value has a confidence score and evidence (page, box, snippet). Missing values are null with confidence 0 and a warning code.
- [x] Contact validation: email format; phone digit count (date ranges are not read as phones); http and https URLs only; GitHub and LinkedIn URLs must be on those hosts.
- [x] Stable error codes: `corrupted_document`, `password_protected`, `scanned_document`, `empty_document`, `too_many_pages`, `document_too_large` (zip-bomb check on DOCX), `unsupported_encoding`, `parse_timeout`, `parse_failed`, `queue_unavailable`, `file_missing`.
- [x] Version history: each parse creates an append-only version (source `upload_parsed`) with its section rows and a parse result.
- [x] Deletion removes the original file at once. This also happens when an account is deleted, through a post-delete signal.
- [x] Frontend: drag-and-drop upload connected to the API, with real upload progress (XMLHttpRequest), parse progress polling, a resume list with two-step delete, and a parsed-result preview with confidence badges, warnings, page text, version history and a re-parse action. The dashboard "Resumes" nav item is enabled.
- [x] Fixed while testing: the frontend `apiRequest` now unwraps the `{data, meta}` envelope. Before this, the Phase 5 auth calls received the whole envelope.

Known gaps and deferred:
- [ ] OCR is not enabled. `RESUME_OCR_ENABLED` exists and the OCR path is written, but Tesseract is not installed here and the path is untested. Scanned PDFs return `scanned_document`.
- [ ] Multi-column detection is a heuristic. It was tested on one synthetic two-column layout only.
- [ ] Name and location use spaCy `en_core_web_sm` when it is available. Without it, pattern rules are used and confidence is lower. The model is a declared dependency (pyproject URL) and it installed here.
- [ ] No browser test of the drag-and-drop UI. Progress and error states are tested with a fake XMLHttpRequest and mocked services.
- [ ] Celery worker and Redis broker not run here. Tests use eager mode, so the real queue path is untested.
- [ ] Deleting a resume keeps its parsed text versions until the retention purge. The purge of soft-deleted resumes was not re-tested in this phase. Originals of failed uploads stay until the user deletes the resume.
- [ ] Parse progress is coarse (10, 40, 80, 100), not per page.
- [ ] Models are not registered in the Django admin, so resume text stays off admin pages.
- [ ] Marketing tool pages still check the file in the browser only and do not upload (there is no account there).
- [ ] Resume analysis and scoring are not part of this phase.

## Phase 7 — Explainable ATS scoring engine (completed 2026-12-20)

Deterministic rules only; no LLM is used for any score (`methodology.llm_used = false`).
Rubric version `1.0.0`. Code: `backend/apps/analysis/scoring/`.

- [x] 37 registered rules across 8 categories (ATS, skills, experience, keywords, achievements,
      formatting, grammar, completeness); boundary tests for each rule.
- [x] Job-targeted weights 20/20/15/15/10/10/5/5 and a separate general rubric (keywords 0%);
      weights overridable via `settings.RESUME_SCORING`, validated to sum to 100.
- [x] Missing information is not applicable (excluded from the denominator) and lowers the
      confidence value instead of being penalised.
- [x] Issues carry ID, category, severity (critical/high/medium/low/passed), original text,
      explanation, suggestion, evidence reference, score impact and a confidence level.
- [x] Score impacts sum to 100 minus the overall score (tested).
- [x] Endpoints: `POST /resumes/{id}/analyze/`, `GET /resumes/{id}/analysis/`,
      `GET /resumes/{id}/scores/`, `GET /resumes/{id}/issues/` (filters `severity`, `category`),
      `GET /resumes/{id}/recommendations/`. Ownership enforced; anonymous access refused.
- [x] `POST /analyses/` now runs the engine (it previously left rows queued).
- [x] Migration `analysis.0003_scoring_engine`.
- [x] Disclaimer: scores are estimates by ResumeIntel AI, not employer ATS results.
- [x] Protected characteristics: no rule reads names, photos or personal attributes.

Not done in this phase (also listed in the methodology `not_evaluated` field):
- Spelling check (no dictionary bundled), graphics detection, scanned-page layout (OCR off),
  semantic embeddings (keyword and skill based only), broken-link checks (links are not fetched).
- Celery and progress tracking: analysis runs synchronously because it is deterministic and fast.
  Duplicate-job prevention is not implemented.
- spaCy is not used by the scoring rules; they rely on the fixed lexicons in `lexicons.py`.
- LLM-generated explanations were not added.

Phases 8 to 18 from the later roadmap request are not started.

## Phase 8 — Analysis dashboard, PDF reports, heatmap and comparison (completed 2026-12-20)

- [x] ReportLab PDF: cover, overview, overall score, ATS, category scores, skills, issues,
      recommendations, priorities, methodology and disclaimer. User text is escaped.
- [x] `ResumeReport` model (migration `analysis.0004_resume_reports`); PDFs in private storage
      (`RESUME_REPORT_ROOT`, default `private_uploads/reports`), removed when the row is deleted.
- [x] `POST /resumes/{id}/reports/`, `GET /resumes/{id}/reports/`, `GET /reports/{id}/download/`
      (owner only; `Cache-Control: private, no-store`).
- [x] `GET /dashboard/overview/` and `GET /dashboard/analytics/` from stored rows; averages use
      each resume's latest completed analysis. Synthetic dashboard figures removed.
- [x] Analysis panel on the resume page: score, confidence, radar and bars, filterable issues,
      passed checks, recommendations, report generation and download.
- [x] Text heatmap (`GET /resumes/{id}/heatmap/?version=`): lines coloured red (critical/high),
      yellow (medium), blue (low), green (numbered action bullet with no issue). Clicking a
      highlighted line shows the original text, issue, severity, explanation, suggestion and impact.
      Coordinates are not used. No rewrite is generated automatically.
- [x] Version comparison (`GET /resumes/{id}/compare/?from=&to=`): line diff with added, removed
      and changed blocks, side by side, plus each version's latest analysis score.
- [x] Recharts charts carry text summaries in their accessible labels.

Still open:
- Original-versus-optimised comparison needs the Phase 12 optimiser.
- Report download links rely on the session cookie on the API origin; check the cookie policy for
  any cross-origin deployment.
- Dashboard analytics aggregate in Python; move to database aggregation as history grows.
- No browser end-to-end test was run.

## Phase 9 — Job description matching (completed 2026-12-20, no embeddings yet)

- [x] Deterministic hybrid matcher in `backend/apps/jobs/matching/`: fixed skill taxonomy with
      aliases and transferable groups (`taxonomy.py`), requirement extraction that keeps the source
      line for every item (`job_profile.py`), and scoring rules (`matcher.py`). No LLM is used.
- [x] Score components: technical skills (required weight 2, preferred 1, transferable credit 0.5),
      experience, education, keyword coverage and project relevance. Components with no evidence
      in the job description or resume are left out and the weights are renormalised. A job with no
      readable requirements gets no score.
- [x] Evidence matrix per requirement: resume evidence line, status (met, transferable, missing,
      uncertain), confidence, explanation and recommended action. Unknown years or degrees are
      "uncertain", never assumed.
- [x] Missing required and preferred skills, missing certifications, transferable skills,
      uncertain requirements and improvement suggestions. Suggestions say not to claim anything
      the candidate has not done.
- [x] `JobMatch` stores `result` (JSON) and `rubric_version` (migration `jobs.0002_matching_engine`).
      Re-running a match replaces the row for that job and resume version.
- [x] Endpoints: `/api/v1/jobs/` (list and create), `/jobs/{id}/` (get, patch, delete),
      `POST /jobs/match/`, `GET /jobs/matches/`, `GET /jobs/matches/{id}/` and `POST /jobs/compare/`
      (2 to 10 jobs, ranked best first). `/job-descriptions/` and `/job-matches/` still work.
- [x] Tests: `backend/tests/test_job_matching.py` (16 tests: extraction, scoring, evidence,
      determinism, ownership and anonymous access). Full backend suite: 306 passed.
- [x] Frontend: `/dashboard/jobs` (paste a job, pick a resume version, match, compare, delete),
      `/dashboard/jobs/matches/[id]` (linkable match page), responsive evidence table with a
      status filter, score shown as an estimate with the disclaimer. Nav enabled. 88 vitest tests pass.

Still open:
- Semantic similarity (Sentence Transformers and pgvector) is not installed. `methodology` reports
  `semantic_similarity: not_enabled`. Add it as an optional component later, off by default.
- Job description file upload (PDF or DOCX) is not supported; paste only.
- `SkillGap` rows are not written yet. The gaps are in `JobMatch.result`.
- Synonym and taxonomy coverage is a fixed list and needs review with real job descriptions.
- Matching runs in the request, not in Celery. Large batches will need the task queue.
- No browser end-to-end test was run.

## Phase 10 — Multi-agent LangGraph resume pipeline (completed 2026-12-20; backend and frontend panels)

- [x] LangGraph pipeline in `backend/ai/graphs/resume_pipeline.py` (FR-801, FR-906): parse, ats,
      match (only with a target job), rewrite, critic, finalize. Dependencies are injected, so the
      graph runs without Django or a network call.
- [x] Scores come only from the deterministic scoring engine. No model generates a score. Tests
      check the pipeline score equals `score_document` on the same text.
- [x] Rewriter (`ai/agents/rewriter.py`): rule-based by default. It removes first-person openers,
      replaces a few weak lead-ins with fixed verbs, and adds a placeholder that asks for a real
      result when a bullet has no number. It never adds a fact.
- [x] Optional LLM proposer (`llm_proposer`), used only when the request sets `use_llm`. Its output
      is always checked by the critic. Without a configured key the request returns 409
      `llm_not_configured`.
- [x] Critic (`ai/agents/critic.py`), deterministic. Rejects a rewrite that adds a number, a skill
      or tool, a protected characteristic, or excess length. A new capitalised name, or the
      placeholder, needs the user to confirm. A seeded set of 60 fabricated-metric rewrites is
      rejected at 100% (FR-906 bar: 95%).
- [x] Failed nodes are recorded by exception class name and route to finalize. The pipeline
      reports `status: failed` with the errors.
- [x] Each node writes an `AgentExecution` row (agent name, status, timings, exception name). Rows
      hold no resume or job text. A test checks this.
- [x] `POST /api/v1/resumes/{id}/agent-pipeline/` (body: optional `target_job`, `use_llm`). Throttled
      with the `analysis` scope. Owner-only.
- [x] `langgraph` and `langchain-core` moved into the main dependencies (no torch). Gemini and
      sentence-transformers stay in the `ai` extra.
- [x] Tests: `backend/tests/test_agent_pipeline.py` (22 tests). Full backend suite: 328 passed.

Still open:
- [x] Frontend: pipeline panel on the resume page (`features/intelligence/pipeline-panel.tsx`). Suggestions are reviewed in the optimizer panel (accept, edit, reject per FR-502).
- [x] Accept, edit and reject are stored per suggestion (optimizer runs, `PATCH /optimizations/suggestions/{id}/`). Checked in the browser on the resume page: accept, edit, reject, apply (new version 3) and the DOCX and TXT exports.
- The live Gemini proposer has no test against the real model (no key in this environment). The
  fake-model path is tested.
- Multi-agent specialists beyond these six nodes (for example a separate critic agent with its own
  model) are not built. The critic is deterministic.
- Pipeline runs inside the request, not in Celery.
- Browser check done on localhost (dev DB, test user). Optimizer decisions, apply and export work. Compare view was not re-checked after the last change.

## Phase 11 — Digital twin, evidence checker and knowledge base (completed 2026-12-20; backend and frontend panels)

- [x] Resume Digital Twin (FR-901): `GET /api/v1/resumes/{id}/twin/` derives roles, bullets, skills,
      education, certifications, projects and achievements from the latest version. Each item keeps
      its line number. The export is validated against `TWIN_SCHEMA` (JSON Schema 2020-12). Nothing
      is inferred beyond the text. The score is the deterministic engine score on the same text,
      so it stays in sync with each new version.
- [x] Evidence checker (FR-902): `GET /api/v1/resumes/{id}/evidence/` checks each experience,
      project and achievement bullet for scope, metric, timeframe and outcome. Each flag names the
      missing element and gives a suggestion that never contains a figure. Rules are in
      `apps/analysis/evidence.py`.
- [x] Evidence precision on a labelled set of 40 claims: 0.985 on the flags (65 correct, 1 false).
      The labels were written by hand from the rule definitions, so this measures agreement with
      those labels, not an independent study. The FR-902 target is 200 independently labelled
      claims with precision of at least 0.8.
- [x] Fix found while measuring: a bare year counted as a metric. Years are now timeframes.
- [x] Knowledge base (FR-802), new `apps.knowledge` app: sources need a recorded licence before
      ingest, stay draft until approved in the admin, and only approved chunks are retrieved.
      Retrieval is keyword overlap, with no model. Evidence flags cite the source ID when an approved
      source matches the element.
- [x] No knowledge content is shipped. The knowledge base is empty until licensed sources are
      ingested. Test sources are labelled as test fixtures.
- [x] Tests: `test_digital_twin.py`, `test_evidence_checker.py`, `test_knowledge_base.py` (22 tests).
      Full backend suite: 350 passed.

Still open:
- [x] Frontend: twin and evidence panels on the resume page. The knowledge base has no API route yet, so it has no frontend.
- Twin edits: the twin is read-only and derives from versions. Editing a field in the twin and
  rewriting the resume text is not built.
- Pgvector embeddings are not used. Retrieval is keyword-based. Semantic retrieval needs pgvector
  and an embedding model.
- Grounded rewrite suggestions (FR-802 citation on rewrites): only the evidence flags cite
  knowledge so far.
- No independent labelled claim set of 200 for FR-902.
- The Phase 3 items for FR-901 and FR-802 further down this file are partly covered by this phase.

## Phase 12 — Resume optimizer (completed 2026-12-20; backend and frontend panels)

- [x] Optimization runs (FR-501): `POST /api/v1/optimizations/` creates a run for a chosen
      `resume_version` via the Phase 10 pipeline (`POST /api/v1/optimizations/`). Each rewrite becomes a suggestion with
      its critic verdict. Runs are stored in `apps.optimizer` with pipeline version and methodology.
- [x] Decision gate (FR-502): each suggestion is `pending`, `accepted`, `edited` or `rejected`.
      Rejected pairs for the same version are not shown again. Suggestions the critic rejected cannot
      be accepted. Suggestions that introduce new facts need explicit confirmation.
- [x] Apply (FR-503): `POST optimizations/{id}/apply/` writes accepted or edited text as a new
      version (source `rewrite_accepted`). Each replaced line keeps its bullet marker. Lines that no
      longer match the text are reported as unmatched, not guessed.
- [x] Compare: `GET optimizations/{id}/compare/` shows a diff and before/after scores from the
      deterministic engine. No model produces a score.
- [x] Export: `GET resume-versions/{id}/export/?file_format=txt|docx`. The query parameter is
      `file_format` because DRF reads `format` for content negotiation.
- [x] Responses are `Cache-Control: private, no-store`.
- [x] Tests: `test_optimizer.py` (17 tests).
- [x] Builder, text-only (the second half of Phase 12): the resume page has an "Edit text" panel. It loads the latest version and saves the edit as a new version (`source: manual_edit`) through the existing `resume-versions/` create. The original version is kept. No visual templates, per FR-503 and NG3. Tests: `test_resume_text_editor.py` (4), `resume-text-editor.test.tsx` (6). A visual builder is not built; it conflicts with NG3.
- [x] FR-601 version trend: `GET resumes/{id}/trend/` returns the last 10 versions, oldest first, with each version's latest completed score (null if never analysed). Owner-only. Score trend panel on the resume page. Tests: `test_version_trend.py` (5). Old versions stay retrievable through `resume-versions/`.
- [x] Frontend: optimizer panel on the resume page (accept, edit, reject, compare, apply, export).

## Phase 13 — Career intelligence (completed 2026-12-20; backend and frontend panels)

- [x] Roadmap generation (FR-904): `POST /api/v1/career/roadmaps/{id}/generate/` with a job match
      adds one milestone per missing required skill, then preferred skill. Repeat calls add nothing.
      Each step says that the user should add the skill only if they have real experience.
- [x] Curated learning links: `LearningResource` (https only, DB constraint) is managed in the admin.
      A step names a resource only when its status is `verified`. Nothing is generated.
- [x] Link check: `manage.py check_learning_links` checks each link live. 2xx and 3xx mark it
      verified, other HTTP codes mark it broken, and network errors mark it unverified. Scheduling
      the weekly run is not set up yet.
- [x] Improvement loop (FR-602): `ImprovementGoal` on one resume, with optional target score and job.
      `POST /career/goals/{id}/cycles/` records a scored snapshot of a newer version.
      `GET /career/goals/{id}/progress/` gives a summary only after 3 cycles, with per-category
      change, the versions compared, and a next action from the lowest category.
- [x] Tests: `test_career_intelligence.py` (20 tests). Backend suite 387 passing.
- [ ] No learning resources are shipped. Roadmap steps say so until staff add verified links.
- [ ] GitHub consistency (FR-905) is not built. It needs legal sign-off first.
- [x] Frontend: career workspace at `/dashboard/career` (profile, roadmaps, milestones, goals, progress).

## Phase 14 — Mock interviews (completed 2026-12-20; backend and frontend panels)

- [x] Question plans: `POST /api/v1/interview-sessions/{id}/generate-questions/` (1 to 12 questions,
      default 8, once per session). Questions come from the job's required and preferred skills
      (casing as in the job text), the job's years requirement, up to two resume bullets the user
      owns, and a fixed behavioural bank. Nothing about the person is invented.
- [x] Answer rubric (`RUBRIC_VERSION` 1.0.0): structure, relevance, specifics and length, each 0 to
      1, weighted to a 0 to 10 score. The breakdown and the fixed-text messages are stored with the
      feedback. Scoring is deterministic and uses no model.
- [x] Feedback is created with each answer (`InterviewFeedback.breakdown`, `rubric_version`).
- [x] Session summary: `GET /api/v1/interview-sessions/{id}/summary/` gives answered and unanswered
      counts, the average score, per-dimension averages, the weakest dimension with its advice, and
      each question's result. It carries the practice-estimate disclaimer.
- [x] Fix found while testing: the relevance tokenizer kept trailing full stops, so "service." did
      not match "service".
- [x] Tests: `test_mock_interviews.py` (12 tests). Backend suite 399 passing.
- [ ] Voice answers and speech-to-text are not built in this Phase 14 flow. Answers are typed. The
      Phase 18 practice flow (`/api/v1/interviews/start/` and related endpoints) does support voice,
      using the browser's speech tools. The Phase 14 endpoints above are unchanged and keep
      rubric 1.0.0.
- [ ] Model-written questions or feedback are not used. Adding them would need an evaluation set.
- [x] Frontend: mock interview workspace at `/dashboard/interviews`.

## Phase 15 — Advanced tools: cover letters (completed 2026-12-20; backend and frontend panels)

Scope chosen by the user: cover letters only. Portfolio analysis, the chatbot and GitHub analysis
are not built in this phase.

- [x] Grounded drafts: `POST /api/v1/cover-letters/{id}/draft/` writes the body from the linked job
      and resume version. It uses only skills that are both required by the job and named in the
      resume, up to two resume bullets unchanged, and the company and role from the job record.
- [x] Missing skills are returned as notes and kept out of the letter, so it never claims them.
- [x] Figure check: every number in a draft must appear in the resume or job text, or the draft is
      refused (`unsupported_figure`).
- [x] Tone changes the opening sentence only. Without a job the draft is generic, and says so.
- [x] Final letters are locked: drafting returns 409 and body edits return 400 until the status is
      set back to draft.
- [x] Tests: `test_cover_letters.py` (10 tests). Backend suite 409 passing.
- [x] Portfolio analysis (`portfolio` app): built in Phase 19 with SSRF limits.
- [ ] Chatbot replies (`chatbot` app): not built. Needs a model key and a grounding spec.
- [ ] GitHub analysis: built in Phase 19 but the flag stays off. Needs legal sign-off (R-12).
- [x] Frontend: cover letter workspace at `/dashboard/cover-letters`.

## Phase 16 — SEO and CMS (completed 2026-12-20; backend and role page frontend)

- [x] Role checker pages (FR-701): `RolePage` with slug, path, role name, unique title, H1, meta
      description, intro and FAQ. Public API `GET /api/v1/seo/role-pages/` (drafts never returned)
      and `GET /api/v1/seo/role-pages/{slug}/` with FAQPage and SoftwareApplication JSON-LD built
      from stored text. FAQ rules: 2 to 10 complete entries, length limits.
- [x] SEO audit: `manage.py audit_seo` reports short or missing titles and descriptions, missing
      H1 or FAQ on role pages, missing blog excerpts, and titles shared across pages. Errors make
      the command fail; warnings do not.
- [x] Sitemap source: `GET /api/v1/seo/sitemap-entries/` lists indexable SEO pages (not noindex),
      published role pages and published posts (`/blog/{slug}`). Drafts are excluded.
- [x] CMS publish check: a published blog post needs an excerpt and a body (model `clean`, so the
      admin enforces it).
- [x] Tests: `test_seo_cms.py` (12 tests). `test_guest_first_score.py` (4 tests) for FR-702.
- [x] No role page content is shipped. Staff must write the FAQs and descriptions; the audit
      reports nothing until they do.
- [x] FR-702 anonymous first score: the guest submission is scored at once by the deterministic
      engine. The stored result has an overall estimate, confidence, issue count and the two most
      important issue messages. Evidence, rewrites and history stay locked. The result never holds
      the submitted text. A scoring failure marks the row failed and records only the error class.
- [x] Frontend: `/resume-checker/[slug]` server page fetches the published role page (404 for drafts
      and unknown slugs), sets metadata from the API, and renders H1, intro, FAQ and escaped
      JSON-LD (`components/marketing/role-page-view.tsx`, `services/seo-api.ts`).
- [x] Frontend tests: `role-pages.test.tsx` (7 tests). Vitest 95 passing; lint, typecheck, format
      and `npm run build` pass; the route is built as dynamic.
- [x] Pilot role pages (drafts, not published): `seo/content/pilot_role_pages.json` holds
      software-engineer and data-analyst, each with 4 FAQs grounded only in repo facts (the eight
      scoring categories, the locked features, the disclaimer, the 24-hour guest data window).
      Loader: `manage.py load_pilot_role_pages` (creates or updates drafts only; never overwrites a
      published page). Tests: `test_pilot_role_pages.py` (7 tests).
- [x] Browser check on localhost: both pages render title, H1, intro, FAQ and the first-score form.
      A sample submission returns the estimate, coverage, issue count, top two issues and locked
      features with no console errors.
- [x] Lighthouse (mobile, production build, Lighthouse 12.8.2). software-engineer: performance 92
      and 92, accessibility 100, best practices 100, SEO 100 and 100. data-analyst: performance 81
      and 94, accessibility 100, best practices 100, SEO 91 once and 100 on the next two runs. The
      SEO 91 run was not reproduced and its cause is not known. Performance varies between runs.
- [x] First-score API timing: 0.05 to 0.10 s over 5 runs (target under 15 s p95).
- [ ] Before go-live (needs a decision): (a) schedule `purge_expired_data --execute`; nothing in the
      repo runs it yet, and the 24-hour guest text promise depends on it. (b) The role page fetch
      caches for 3600 s, so an unpublished page stays live for up to an hour. Lower `revalidate` or
      add on-demand revalidation. (c) Set `NEXT_PUBLIC_SITE_URL` to the real domain; the canonical
      URL currently defaults to localhost. (d) Staff review the pilot pages and publish them in the
      admin. They stay drafts until approved.

## Phase 17 — AI career intelligence: skill gaps, plans, projects and progress (backend and first frontend part done)

Built (backend, deterministic; no model is used):
- [x] Skill dependency graph: `apps/career/learning_graph.py`. `PREREQUISITES` is a hand-reviewed
      list of which skills usually come first. It is a planning aid, not a claim about any person or
      course. A cycle raises `GraphError`. Test: `tests/test_learning_plan.py`.
- [x] Gap analysis in the spec's categories: existing skills, missing mandatory, missing preferred,
      transferable (with the skills they come from), skills requiring improvement (matcher rows
      marked uncertain), and supporting skills (prerequisites of gaps the user does not have).
- [x] Skill radar data: one 0 to 1 level per skill from the matcher's evidence status (met 1,
      transferable 0.5, uncertain 0.25, missing 0).
- [x] Prioritisation: required gaps 3, prerequisites 2, preferred gaps 1. Prerequisites come first.
      Skills already held are skipped.
- [x] Plans for 30, 60, 90 and 180 days (5, 9, 13 and 26 weeks), within the user's weekly study
      hours. Each week has an objective, learning items with prerequisites, verified resources only,
      exercises, a self-check assessment, interview preparation, and milestones. Work that does not
      fit is listed as `beyond_plan`.
- [x] Hours and weeks are labelled as estimates in every response (`estimate_note`). Experience level
      scales them (student 1.3, junior 1.0, mid 0.8, senior 0.6). These are fixed-rule estimates, not
      measured times.
- [x] Portfolio project recommendations: `apps/career/project_engine.py`, seven templates written for
      this product. Each has title, problem statement, stack, required skills, features, milestones,
      expected outcomes and estimated weeks. No template contains a link or a course.
- [x] API: `POST /api/v1/career/learning-plans/` with `job_match` (must be the caller's), duration,
      weekly study hours, experience level, learning style, existing skills and target role. It is
      stateless: nothing is stored.
- [x] Milestone completion notifies the owner (`Notification`, kind `system`) when a milestone first
      becomes done. Repeats do not notify again.
- [x] Tests: `tests/test_learning_plan.py` (29 tests).

Frontend (Learning plan panel on `/dashboard/career`):
- [x] Configuration form: job match, duration, weekly study hours (1 to 40), experience level,
      learning style, existing skills and target role. Files: `features/career/learning-plan-panel.tsx`.
- [x] Skill radar: `features/career/skill-radar.tsx`, with a text list of levels for screen readers.
- [x] Weekly plan, dependency edges, beyond-plan list, portfolio project cards, and estimate labels:
      `features/career/learning-plan-result.tsx`. Tests: `tests/learning-plan-ui.test.tsx` (6 tests).
- [x] Browser check: the panel renders on the career page. The test user has no finished job match,
      so only the empty state was seen live. The full build flow is covered by the unit tests.

Still open:
- [ ] Browser check of a full plan build needs a finished job match in the dev database.
- [ ] Learning timeline and weekly progress view, and the progress dashboard.
- [ ] Plans and settings are not saved per user. Each request recomputes the plan.
- [ ] Weekly progress and skill-gap reduction over time: needs stored plan snapshots, or it can use
      the improvement goals in Phase 13.
- [ ] Learning resources: none are shipped. Staff must add links and run `check_learning_links`.
      The weekly link check is still not scheduled.
- [ ] Learning style changes only the number of exercises. Target job priority comes from the match,
      not from career goals.
- [ ] Notifications for plan updates beyond milestone completion.

## Phase 18 — AI recruiter simulation and mock interview system (completed 2026-12-23; backend and frontend)

Both features are deterministic and rule-based, like the rest of the project. No model writes the
questions, feedback or scores. Every output is labelled as a practice estimate or AI simulation. Neither
feature is a hiring decision.

### Recruiter simulation
- [x] Five modes: HR Recruiter, Technical Recruiter, Hiring Manager, Startup Recruiter, Enterprise
      Recruiter (`backend/apps/interviews/recruiter.py`, `RECRUITER_VERSION` 1.0.0). Each mode gives a
      first impression, resume clarity, relevant qualifications (matched by the job matcher when a job
      is chosen), strengths, potential concerns, interview questions and recommended improvements.
- [x] Every result carries the disclaimer "AI simulation for practice. This is not an actual hiring
      decision". There is no overall score and no hire or no-hire output.
- [x] Concern and strength lines cite resume line numbers only for bullet-specific signals (metrics,
      length fit, ownership). Section-level signals cite no lines.
- [x] Personal details in the resume (name, date of birth, age, gender) are not read or repeated.
- [x] API: `/api/v1/recruiter-simulations/` (list, create, delete; owner-scoped). Stored in
      `RecruiterSimulation`. Admin view is private.
- [x] Frontend: `/dashboard/recruiter` (`features/recruiter/recruiter-simulation-panel.tsx`).
- [x] Tests: `backend/tests/test_recruiter_simulation.py` (21 tests); `frontend/tests/recruiter-simulation-ui.test.tsx` (7 tests).

### Mock interviews (practice flow)
- [x] Interview types: HR, technical, behavioural, project-based, fresher, role-specific. Difficulty
      easy, medium, hard (`plans.py`): easy has 5 questions and 180 s per answer with no follow-ups;
      medium has 7 questions and 120 s; hard has 9 questions and 90 s. Both medium and hard allow
      follow-ups.
- [x] Questions come from the resume, the Career Digital Twin (`build_twin`), the job's required skills
      and responsibilities, and fixed banks. The plan is fixed when the interview starts.
- [x] Endpoints: `POST /api/v1/interviews/start/`, `GET /api/v1/interviews/{id}/` (state, for session
      recovery), `POST /api/v1/interviews/{id}/answer/`, `POST /api/v1/interviews/{id}/complete/`,
      `GET /api/v1/interviews/{id}/feedback/`, `GET /api/v1/interviews/history/` (with analytics), and
      `DELETE /api/v1/interviews/{id}/transcript/`.
- [x] State rules: answers must come in order (409 `not_current_question`), a repeat answer is refused
      (409 `already_answered`), and completed interviews refuse answers (409 `interview_completed`).
- [x] Adaptive follow-ups: when the weakest dimension scores below 0.5, one follow-up is added after the
      question, for medium and hard only, up to 16 questions in total.
- [x] Timer: the client sends `elapsed_seconds` (0 to 3600) and the server flags `timed_out`.
- [x] Evaluation (`evaluation.py`, `EVALUATION_VERSION` 2.0.0): four dimensions (relevance,
      technical coverage, completeness, clarity), each 0 to 1. The score is a weighted mean that depends
      on the interview profile. Unmeasured dimensions are dropped and the weights rescaled. Each answer
      gets an outline with bracket placeholders built from the user's own sentence, and a suggested
      follow-up when a dimension is weak.
- [x] Voice: optional. It needs explicit consent (`voice_consent` on start). Speech-to-text and
      text-to-speech use the browser's SpeechRecognition and speechSynthesis (`frontend/lib/speech.ts`).
      The server receives and stores no audio. The browser's speech service may receive audio in some
      browsers. The consent text says so.
- [x] Transcript deletion: removes answers, feedback and questions. The session row (type, difficulty,
      dates) is kept, marked `transcript_deleted_at`. The local draft is cleared in the browser.
- [x] Session recovery: the active interview id is kept in local storage, and the server state is
      the source of truth. A reload resumes the same question and timer.
- [x] Frontend: `/dashboard/interviews/practice` (setup, live session, report, history with analytics)
      under `features/interviews/practice/`.
- [x] Tests: `backend/tests/test_interview_evaluation.py` (41 tests),
      `backend/tests/test_interview_conversation.py` (26 tests),
      `frontend/tests/interview-practice-ui.test.tsx` (18 tests).
- [x] Migration `interviews.0003_practice_interviews_and_recruiter`.
- [x] Backend suite 575 passing. `ruff check`, `ruff format --check` and `spectacular --validate
      --fail-on-warn` clean. Frontend 154 tests in 20 files passing, with `tsc`, lint and prettier clean.
- [x] Browser check on localhost: setup, a live interview with a follow-up, reload recovery, and a
      recruiter simulation all rendered. The recruiter line-reference fix was checked by unit test only,
      not in the browser.

Decisions and limits:
- [ ] Technical "correctness" is concept coverage only. Claims are not verified; the feedback says so.
- [ ] No language model is used. Model-written questions and feedback would need an evaluation set first.
- [ ] Voice was not tested with a real microphone. The browser check covered the text path and the
      consent and permission UI.
- [ ] Browser speech services may send audio to a third party. This is stated in the consent text but
      cannot be controlled by the server.
- [ ] No extra quota: the existing interview usage counter is the only limit.
- [ ] Dev database test data (one in-progress "Analyst" interview and one recruiter simulation) was
      left in place. Deleting it needs approval.

## Phase 19 — Portfolio analyzer, GitHub profile analyzer and cover letter generator (completed 2026-12-23; backend and frontend)

These are rule-based checks. No model writes the reports, and no tool gives an overall score. Every
result says what the analyzer could see. Neither tool judges ability or hiring fit.

### Portfolio website analyzer (`backend/apps/portfolio/`)
- [x] `POST /api/v1/portfolio-analyses/` takes a URL and returns the stored check. Owner-scoped. The
      list endpoint returns the history. Scope `portfolio`, 10 per hour.
- [x] URL and SSRF protection (`backend/core/safe_http.py`): http and https only, no credentials, ports
      80 and 443 only, a dotted public host, no localhost-style suffixes, literal IPs must be public.
      Every resolved address must be public. The connection is pinned to the checked IP. Redirects are
      followed by hand, at most 3, and each hop is checked again. Responses are capped at 1 MB and the
      time at 5 s per request.
- [x] robots.txt is read for the analyzer's agent name (`backend/core/web_policy.py`). A 401 or 403, a
      5xx, or an unreachable robots.txt blocks the check (fail closed). A 404 allows it.
- [x] Static checks (`backend/apps/portfolio/analysis.py`): structure and navigation, project sections,
      contact routes (names only, never the address), accessibility basics (alt text, labels, landmarks),
      metadata (title, description, viewport, Open Graph), technical SEO (robots, sitemap, canonical),
      broken same-host links, and external link count. Each check is pass, warn, fail or info.
- [x] Recommendations are ranked by priority from a fixed map. No score is shown.
- [x] Frontend: `/dashboard/portfolio` (`features/portfolio/portfolio-analyzer.tsx`). Plain-language
      messages for each refusal reason.
- [x] Tests: `backend/tests/test_safe_http.py`, `backend/tests/test_portfolio_analysis.py` (88 tests across
      both files), `frontend/tests/portfolio-analyzer-ui.test.tsx` (7 tests).
- [x] Migration `portfolio.0002_portfolio_report` (final_url, failure_reason, report).

### GitHub profile analyzer (`backend/apps/github_analysis/`)
- [x] `POST /api/v1/github-analyses/` with a username, consent (required), and optional job and resume
      version (both owned by the user). Scope `github`, 10 per hour.
- [x] Public endpoints only. Forks and archived repositories are skipped. At most 5 repositories are
      analysed, plus the profile and repository list. The optional `GITHUB_API_TOKEN` is used only for
      rate limits and only as a bearer token. The analysis stops early when the rate limit is low and
      reports itself as partial. Private repositories are never requested.
- [x] Checks (`rules.py`): README sections (installation, usage, testing, licence), project structure,
      test folder and test command in CI workflows, deployment files, project relevance from language,
      topics and description, and resume-to-repository consistency (with resume line references).
- [x] Repository count and commit frequency are reported but not used as measures of ability. The
      report says so.
- [x] README suggestions use bracket placeholders. Portfolio ideas come from the project engine, with
      no invented metrics.
- [x] Frontend: `/dashboard/github` (`features/github/github-analyzer.tsx`).
- [x] Tests: `backend/tests/test_github_analysis.py` (28 tests), `frontend/tests/github-analyzer-ui.test.tsx`
      (7 tests). These use a fake GitHub transport. No test calls the live API.
- [x] Migration `github_analysis.0002_github_report`.
- [ ] **The feature flag `FEATURE_GITHUB_ANALYSIS` stays OFF.** The consent text is still "draft-1"
      and needs legal sign-off (R-12). With the flag off, creating an analysis returns 403.
- [ ] Without a server token, GitHub allows 60 unauthenticated requests per hour per address. A single
      run can use most of that. The analysis reports a partial result when it runs low.

### AI cover letter generator (`backend/apps/cover_letters/`)
- [x] Six tones: professional, formal, concise, enthusiastic, fresher, experienced. Each has three
      openings and three closings. A migration maps the old `friendly` tone to `enthusiastic` and
      `confident` to `professional`.
- [x] `POST /api/v1/cover-letters/{id}/draft/` takes tone, variant (0 to 2) and `company_info` (up to
      2000 characters). It returns the body, the claims, the verified achievements and notes. Usage is
      recorded per draft. Scope `cover_letter`, 60 per hour.
- [x] Grounding: achievements are only resume bullets or twin items with a metric or outcome. Company
      details are quoted from what the user typed, with "from the details I gathered". Nothing is looked
      up online. Years of experience appear only when the resume states them. The figure check still
      applies.
- [x] Regeneration rotates the wording (variant) and keeps the facts the same.
- [x] Export: `GET /api/v1/cover-letters/{id}/export/?output=pdf|docx` (the query name is `output`
      because DRF reserves `format`). PDF uses reportlab and DOCX uses python-docx, with the stored text
      only. Empty letters return 400.
- [x] Frontend: `/dashboard/cover-letters`. Tone selector, company details field, regenerate, save, and
      PDF and DOCX download.
- [x] Tests: `backend/tests/test_cover_letter_generator.py` (tones, grounding, figure check, no invented
      company, years, regeneration, usage, throttle, export content, escaping, audit without letter
      text), `frontend/tests/cover-letter-generator-ui.test.tsx` (6 tests). Phase 15 tests updated.

### Verification
- [x] Backend suite: 735 passing. `ruff check` and `ruff format --check` clean. `spectacular --validate
      --fail-on-warn` exit 0. `makemigrations --check` reports no changes.
- [x] Frontend: 173 tests in 23 files passing. `tsc --noEmit`, lint and prettier clean.
- [ ] Live browser check on localhost not done for these three modules. Only unit and API tests cover them.
- [ ] Portfolio analysis runs inside the request (up to about 25 s). There is no background worker.
- [ ] Portfolio layout and responsive checks are partial. External CSS and JavaScript are not fetched, and
      no page is rendered. Same-host links only, at most 15, with a 25 s budget for the link checks.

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
- [x] Resume Digital Twin (FR-901): `apps/analysis/twin.py`, `tests/test_digital_twin.py` (Phase 11)
- [x] Resume Evidence Checker (FR-902): `apps/analysis/evidence.py`, `tests/test_evidence_checker.py` (Phase 11)
- [x] Interactive Resume Heatmap (FR-903): `apps/analysis/heatmap.py`, `tests/test_heatmap_compare.py` (Phase 8)
- [ ] Multi-agent orchestration (FR-906): six-node LangGraph pipeline is built (Phase 10, `tests/test_agent_pipeline.py`). Extra specialist agents, with their own models, are not built.
- [ ] RAG knowledge base with pgvector (FR-802) and source licensing check
- [ ] Scanned-PDF handling (FR-204), if Phase 1 data shows demand
- [ ] Scale role pages to roles that met the Phase 1 threshold

## Phase 3 — Career intelligence
- [x] Personalized career roadmaps (FR-904) with link checking (see Phase 13)
- [x] Career Improvement Loop (FR-602) (see Phase 13)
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
