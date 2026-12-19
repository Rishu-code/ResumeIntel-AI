# ResumeIntel AI — Project Plan and Roadmap

Status: Planning only. No application development has started.
Date: 2026-12-19.
Related: [PRODUCT_REQUIREMENTS.md](PRODUCT_REQUIREMENTS.md) · [FEATURE_REQUIREMENTS.md](FEATURE_REQUIREMENTS.md) · [RISK_ANALYSIS.md](RISK_ANALYSIS.md) · [TASKS.md](../TASKS.md)

Dates are proposals [A]. Durations assume a small team (2–3 engineers, 1 designer part-time, 1 product owner, part-time AI engineer and SEO support). Re-plan after Phase 0 exit.

## 1. Technology stack

| Layer | Choice | Reason | Decision status |
|---|---|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS, shadcn/ui | SSR for SEO; typed UI | [D] given |
| Backend API | Django, Django REST Framework | Given; mature auth and admin | [D] given |
| Database | PostgreSQL | Given | [D] given |
| Vector search | pgvector (inside PostgreSQL) | Avoids a second database in MVP | [D] given |
| AI orchestration | LangChain, LangGraph | Given; graph state for pipeline | [D] given |
| LLM | Gemini | Given | [D] given; model tier and eval harness to be chosen |
| Background jobs | Celery, Redis | Given | [D] given |
| Deployment | Docker, Nginx | Given | [D] given |

Open technical decisions (must close in Phase 0):
- Gemini model tier and cost per analysis.
- Whether LangGraph runs inside Celery workers (proposal: yes).
- File storage for uploads (object storage vs database). Proposal: object storage with encryption; decide before Phase 1.
- Embedding model and dimension for pgvector.
- Auth approach: Django session vs JWT for the Next.js client. Proposal: session-based auth with CSRF protection, since client and API share a domain.
- Hosting target (single VPS with Docker Compose vs managed cloud). Decide with cost estimate.

## 2. Repository layout (created 2026-12-19; supersedes the original proposal)

The original proposal placed `ai/` and `infra/` at the top level. The layout actually built follows the foundation brief: `ai/` lives inside `backend/`, and deployment files live in `infrastructure/`.

```
resumeintel-ai/
  frontend/        Next.js app (App Router, TypeScript, Tailwind, shadcn/ui)
  backend/         Django project, DRF apps, core/, ai/ (LangGraph, prompts, eval sets later)
  infrastructure/  docker/ (Dockerfiles), nginx/
  docs/            Planning documents and ARCHITECTURE.md
  scripts/         verify.ps1
  .github/workflows/
  docker-compose.yml, docker-compose.prod.yml, .env.example, README.md, TASKS.md
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the diagrams and [../README.md](../README.md) for run instructions.

## 3. Phases

### Phase 0 — Planning and validation (2–3 weeks)
Exit criteria:
- Documents in `docs/` reviewed and signed off by product owner.
- Competitor verification complete (LiveCareer read, logged-in gating tests, pricing from pricing pages).
- Keyword research and pilot role list chosen.
- 8–10 user interviews per priority persona completed (or scheduled with dates).
- Labelled evaluation sets started (parsing, bullets, match pairs).
- Open technical decisions in §1 closed or time-boxed.
- Risk register reviewed.

### Phase 1 — MVP (10–12 weeks after Phase 0)
Scope: FR items marked Must (and Should where noted) in [FEATURE_REQUIREMENTS.md](FEATURE_REQUIREMENTS.md) §11, phase P1.

Milestones:
- M1.1 (week 2) Foundations: repository, Docker Compose, CI (lint, tests), auth skeleton, consent flow.
- M1.2 (week 4) Ingestion: PDF/DOCX upload, parsing, storage, deletion path.
- M1.3 (week 6) Analysis: ATS checks with evidence, score, determinism tests, LangGraph single pipeline.
- M1.4 (week 8) Matching: job ingest, match score, keyword gap view.
- M1.5 (week 9) Rewrites: suggestions with fabrication checks, accept/reject, versions, export.
- M1.6 (week 10) Public pages: main checker and two role pilots, SSR, SEO checks.
- M1.7 (week 11) Hardening: security review, load test, privacy review, accessibility pass.
- M1.8 (week 12) Private beta launch with 50–100 users [A].

### Phase 2 — Advanced analysis (8–10 weeks)
- Resume Digital Twin (FR-901), Evidence Checker (FR-902), Heatmap (FR-903).
- Multi-agent orchestration (FR-906) and RAG knowledge base (FR-802).
- Scale role pages to the roles that met the Phase 1 threshold.

### Phase 3 — Career intelligence (8–10 weeks)
- Career roadmaps (FR-904), Improvement Loop (FR-602).
- GitHub consistency (FR-905), only after legal review and consent design sign-off.

### Phase 4 — Coach and scale (later, not scheduled)
- Batch and coach tools (J8). Requires its own requirement document.
- Multi-language and paid partnership channels: only if Phase 1–3 metrics justify.

## 4. Delivery practices

- Two-week sprints. Backlog in TASKS.md (migrated to the tracker when the team is set up).
- Definition of done for each FR: acceptance criteria met, tests written, privacy check passed, docs updated.
- Evaluation harness: every AI prompt or model change re-runs the labelled sets; results stored with the version.
- Reviews: design review before each phase; security review before beta.

## 5. Testing strategy

| Level | Tooling [A] | Scope |
|---|---|---|
| Unit | pytest, Jest/Vitest | Rules, score formula, parsers |
| API | pytest + DRF test client | Contracts, auth, permissions |
| Frontend | Vitest, Playwright | Components, critical journeys J1–J5 |
| AI evaluation | Custom harness | Parsing, bullet flags, match, rewrite safety |
| Performance | k6 or Locust | 50 concurrent analyses, p95 targets |
| Security | Dependency scanning, OWASP ZAP baseline | Before beta |
| Accessibility | axe in CI, manual check | WCAG 2.1 AA |

## 6. Environments

- Local: Docker Compose (Postgres with pgvector, Redis, Django, Celery worker, Next.js dev).
- Staging: production-like, synthetic data only.
- Production: Nginx in front of Next.js and Django, TLS, backups, log redaction.

## 7. Cost model (to be filled)

Cost drivers to estimate before Phase 1 exit:
- Gemini calls per analysis (parse + checks + match + rewrite): tokens in and out.
- Hosting and database.
- Storage for uploads, with deletion policy.
- Email delivery for sign-up and reports.
- Monitoring.

Each analysis cost must be measured in staging. Do not publish pricing until measured.

## 8. Business model options (not decided)

| Option | Notes |
|---|---|
| Freemium with monthly plan | Competitors show this pattern (Rezi Pro $29/mo [R]; Novoresume Pro AI uses [R]). Pricing to be tested. |
| Credits for AI analysis | Matches cost model; MiniWebtool uses daily credits [V]. |
| B2B for career centres | Phase 4. |

Decision needed before Phase 1 beta: which limits apply to free users.

## 9. Team roles (proposed)

- Product owner: scope, priorities, acceptance.
- Tech lead: architecture, reviews, security.
- Backend engineers (2): Django, Celery, pgvector, LangGraph pipeline.
- Frontend engineer (1): Next.js, SEO, accessibility.
- AI engineer (part-time, 1): prompts, evaluation harness, cost.
- Designer (part-time): flows, heatmap, accessibility.
- SEO specialist (part-time): keyword research, page specs, measurement.

## 10. Dependencies and critical path

Critical path: data and labelled evaluation sets → ATS checks and score → match → rewrite safety → beta.

Parallel work that can start in Phase 0: frontend shell, auth, deployment skeleton, SEO research.

## 11. Release criteria for private beta

- All Must FRs in P1 pass acceptance tests.
- Zero open critical or high security findings.
- Privacy notice, deletion, and export tested end to end.
- Evaluation thresholds met or documented exceptions accepted by product owner.
- Two pilot role pages pass SEO checks.
- Cost per analysis measured and within budget [A].

## 12. Change control

- Requirement changes are recorded in the relevant document with date and reason.
- Scope changes after Phase 1 start go through the product owner.
- Decisions marked [D] are changed only with a note explaining the reason.
