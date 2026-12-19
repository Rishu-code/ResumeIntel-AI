# ResumeIntel AI — Feature Requirements

Status: Planning. Date: 2026-12-19.
Related: [PRODUCT_REQUIREMENTS.md](PRODUCT_REQUIREMENTS.md), [USER_JOURNEYS.md](USER_JOURNEYS.md), [TASKS.md](../TASKS.md).

Format: each requirement has an ID, a priority (MoSCoW), a phase, and acceptance criteria. Criteria are measurable; see section 12 for the test approach. Criteria with [A] are proposed targets to be validated.

Phases: **P0** planning (now) · **P1** MVP · **P2** advanced · **P3** career intelligence · **P4** coach and scale.

---

## 1. Accounts and onboarding

### FR-101 Sign-up and login
- Priority: Must · Phase: P1
- Description: email and password sign-up; login; logout; password reset. Optional Google sign-in [A].
- Acceptance:
  - A new user can register and reach the dashboard in ≤ 3 steps.
  - Password reset email arrives within 2 minutes in 95% of tests.
  - Passwords are hashed (Django default hasher, or stronger) and never logged.
  - Rate limit: ≤ 5 failed logins per 15 min per account.

### FR-102 Consent and privacy notice
- Priority: Must · Phase: P1
- Description: before first upload, user accepts a notice covering what is stored, AI processing (Gemini), retention, and deletion.
- Acceptance: consent is recorded with timestamp and notice version; upload is blocked until consent is recorded.

### FR-103 Account deletion and data export
- Priority: Must · Phase: P1
- Acceptance:
  - User can request export of their resumes and results as JSON within the app.
  - Deletion removes resumes, derived data, vector embeddings, and cached AI outputs; completes within 30 days; a test verifies no rows remain for the user ID.

## 2. Resume ingestion

### FR-201 Resume upload (PDF, DOCX)
- Priority: Must · Phase: P1
- Acceptance:
  - Accepts PDF and DOCX up to 5 MB [D]. Other types rejected with a clear message.
  - Virus scan or content-type check before parsing.
  - Upload returns a job ID within 2 s; progress visible.

### FR-202 Resume paste
- Priority: Should · Phase: P1
- Acceptance: plain text up to 20,000 characters accepted; treated as the same resume type as uploads.

### FR-203 Parsing and structure extraction
- Priority: Must · Phase: P1
- Description: extract contact block, sections (summary, experience, education, skills, projects), bullets, dates, and links.
- Acceptance:
  - On a test set of 50 resumes (mixed templates), section detection F1 ≥ 0.9 [A].
  - Date and link extraction recall ≥ 0.95 [A].
  - Parsing failures show which part failed and offer paste fallback.

### FR-204 Scanned-PDF handling
- Priority: Could · Phase: P2
- Acceptance: scanned PDFs detected; user told that analysis is limited; OCR is optional and out of MVP.

## 3. ATS and resume analysis

### FR-301 ATS checks with evidence
- Priority: Must · Phase: P1
- Description: rule-based and model-based checks (contact details, standard headings, date formats, length, bullet structure, file readability, keyword use). Each failed or weak check links to the text span that caused it.
- Acceptance:
  - 100% of displayed check results include an evidence span or an explicit "document-level" marker.
  - Rule-based checks are deterministic: same input gives the same output in 10 of 10 reruns.
  - Each check has a plain-language explanation and a "why it matters" line, reviewed for accuracy.

### FR-302 Resume score
- Priority: Must · Phase: P1
- Description: overall score 0–100 and category scores (format, content, impact, clarity, keywords, sections). Score formula is documented and versioned.
- Acceptance:
  - Score formula version is stored with each result.
  - Same resume, same version → same score (determinism test).
  - Changing one check changes the score by the documented weight, verified by unit tests.

### FR-303 Impact and achievement analysis
- Priority: Should · Phase: P1
- Description: flags bullets without outcome, scale, or metric. Feeds the Resume Evidence Checker (FR-902) in P2.
- Acceptance: on a labelled set of 200 bullets, flag precision ≥ 0.8 and recall ≥ 0.7 [A].

### FR-304 Readability and language checks
- Priority: Should · Phase: P1
- Acceptance: grammar and spelling issues listed with suggested fixes; no more than 5% false positives on a sample of 100 resumes [A].

## 4. Job matching

### FR-401 Job description ingest
- Priority: Must · Phase: P1
- Description: user pastes job text (URL import is out of MVP [D]).
- Acceptance: text up to 10,000 characters; extracted required skills, tools, and role title shown for user confirmation.

### FR-402 Resume-to-job match
- Priority: Must · Phase: P1
- Description: match score plus matched and missing keywords/skills, using both keyword rules and semantic similarity (embeddings via pgvector).
- Acceptance:
  - Each missing keyword is linked to where it appears in the job text.
  - Match score reproducible within ±2 points on rerun.
  - Evaluated on a labelled set of 30 resume–job pairs, agreement with human rating ≥ 0.7 [A].

### FR-403 Keyword gap view
- Priority: Must · Phase: P1
- Acceptance: user can see matched and missing items, filter by importance, and mark an item "I have this" (creates a suggestion prompt, not a claim).

## 5. Optimization and rewrites

### FR-501 Rewrite suggestions
- Priority: Must · Phase: P1
- Description: AI suggests rewrites for flagged bullets. Suggestions must not invent facts; any number or tool not in the original text is marked as "needs your confirmation".
- Acceptance:
  - 0 suggestions introduce a metric, employer, or tool absent from the source, on a test set of 100 bullets (automated check + human review sample).
  - User can accept, edit, or reject each suggestion.

### FR-502 Accept/reject workflow and versioning
- Priority: Must · Phase: P1
- Acceptance: accepted changes create a new resume version; rejected suggestions are not re-shown for the same version.

### FR-503 Export of improved resume
- Priority: Should · Phase: P1
- Acceptance: export to DOCX and plain text; formatting is basic (no visual templates in MVP).

## 6. History and improvement

### FR-601 Resume versions and score trend
- Priority: Must · Phase: P1
- Acceptance: each analysis stored as a version; trend chart shows last 10 versions; old versions retrievable.

### FR-602 Career Improvement Loop (P3, planned)
- Priority: Should · Phase: P3
- Description: user sets a goal (role, target score or match). System tracks progress across cycles and proposes the next action.
- Acceptance: after 3 cycles, progress summary shows changes per category with links to the versions compared.

## 7. Public SEO tools

### FR-701 Public role-specific checker pages
- Priority: Must · Phase: P1 (pilot two pages) · P2 (scale)
- Description: server-rendered pages for role families (for example, software engineer, data analyst). Each page offers a limited first score without sign-up [D].
- Acceptance:
  - Each page has unique title, meta description, H1, FAQ, and structured data (FAQPage, SoftwareApplication).
  - Lighthouse SEO score ≥ 95 on each pilot page [A].
  - First score without sign-up returns in < 15 s at p95 and stores no personal data unless the user opts in.

### FR-702 Anonymous first score
- Priority: Must · Phase: P1
- Description: limited check without an account. Full evidence and rewrites require sign-up.
- Acceptance: anonymous uploads are deleted within 24 h unless the user signs up and links them [D]. Deletion is tested.

## 8. Multi-agent AI and RAG

### FR-801 Analysis pipeline (LangGraph)
- Priority: Must (single pipeline in P1) · Phase: P1 → P2 multi-agent
- Description: stages — parse, check, score, match, rewrite, critique — as graph nodes with typed state. Each node logs its inputs and outputs (without raw resume text in logs).
- Acceptance:
  - A failed node retries at most 2 times, then returns partial results with a clear status.
  - Each node has unit tests with fixed fixtures.

### FR-802 Retrieval for career knowledge (RAG)
- Priority: Should · Phase: P2
- Description: a curated knowledge base (role descriptions, skill taxonomy, ATS guidance) stored with pgvector; used to ground match and rewrite suggestions.
- Acceptance:
  - Every grounded suggestion cites its knowledge source ID.
  - Knowledge base licensing and source list recorded before ingest.

### FR-803 AI usage limits and cost tracking
- Priority: Must · Phase: P1
- Acceptance: per-user daily and monthly AI-call caps; cost per analysis logged; alert when average cost per analysis exceeds budget [A].

## 9. Advanced differentiators (P2–P3)

### FR-901 Resume Digital Twin
- Priority: Should · Phase: P2
- Description: structured model of the resume (roles, projects, skills, achievements, evidence) that edits and scores stay in sync with.
- Acceptance: editing any twin field updates the score in < 5 s; export of the twin as JSON validates against a schema.

### FR-902 Resume Evidence Checker
- Priority: Should · Phase: P2
- Description: for each claim (for example, "improved latency"), checks for scope, metric, timeframe, and outcome; shows what is missing.
- Acceptance: precision ≥ 0.8 on a labelled claim set of 200 [A]; every flag shows the missing element.

### FR-903 Interactive Resume Heatmap
- Priority: Could · Phase: P2
- Description: section and bullet view coloured by score contribution; hover explains the reason.
- Acceptance: keyboard-accessible; screen reader announces the score reason; tested in 5 usability sessions.

### FR-904 Personalized career roadmap
- Priority: Could · Phase: P3
- Description: skill gap from resume to a target role, with ordered learning steps. Learning resources are curated, not generated.
- Acceptance: each roadmap step links to a source with a verified URL; broken-link check runs weekly.

### FR-905 Resume-to-GitHub consistency
- Priority: Could · Phase: P3 (requires legal review)
- Description: with explicit OAuth consent, read public repositories and compare to resume claims (languages, frameworks, project names). Reports possible mismatches; never asserts fraud.
- Acceptance:
  - Only public data read; consent can be revoked and cached data is deleted within 24 h.
  - Output uses neutral wording ("not found in public repos"); tested against 20 wording checks.
  - Precision on a labelled set of 30 profiles ≥ 0.75 [A].

### FR-906 Multi-agent orchestration
- Priority: Should · Phase: P2
- Description: specialist agents (parser, ATS checker, matcher, rewriter, critic) coordinated by LangGraph. The critic checks rewrites against FR-501 rules.
- Acceptance: critic rejects ≥ 95% of seeded fabricated-metric rewrites in a test set [A].

## 10. Non-functional requirements (feature-level)

Full NFR list is in [PRODUCT_REQUIREMENTS.md](PRODUCT_REQUIREMENTS.md) §7. Feature-specific ones:

- NFR-F1: first analysis result in under 10 s at p50 for a 2-page resume (excluding LLM queue wait, which is reported separately).
- NFR-F2: background jobs (Celery) retry with backoff; no job lost on worker restart (tested).
- NFR-F3: AI prompts and outputs versioned; a prompt change requires re-running the evaluation set.
- NFR-F4: no resume text in application logs, error reports, or analytics events (automated check).

## 11. Requirement summary

| ID | Feature | Priority | Phase |
|---|---|---|---|
| FR-101 | Sign-up and login | Must | P1 |
| FR-102 | Consent notice | Must | P1 |
| FR-103 | Delete and export | Must | P1 |
| FR-201 | Upload PDF/DOCX | Must | P1 |
| FR-202 | Paste text | Should | P1 |
| FR-203 | Parsing | Must | P1 |
| FR-204 | Scanned PDF | Could | P2 |
| FR-301 | ATS checks with evidence | Must | P1 |
| FR-302 | Resume score | Must | P1 |
| FR-303 | Impact analysis | Should | P1 |
| FR-304 | Readability/language | Should | P1 |
| FR-401 | Job ingest | Must | P1 |
| FR-402 | Resume–job match | Must | P1 |
| FR-403 | Keyword gap view | Must | P1 |
| FR-501 | Rewrite suggestions | Must | P1 |
| FR-502 | Accept/reject versions | Must | P1 |
| FR-503 | Export | Should | P1 |
| FR-601 | Versions and trend | Must | P1 |
| FR-602 | Improvement loop | Should | P3 |
| FR-701 | Role checker pages | Must | P1/P2 |
| FR-702 | Anonymous first score | Must | P1 |
| FR-801 | LangGraph pipeline | Must | P1/P2 |
| FR-802 | RAG knowledge base | Should | P2 |
| FR-803 | AI cost limits | Must | P1 |
| FR-901 | Resume Digital Twin | Should | P2 |
| FR-902 | Evidence Checker | Should | P2 |
| FR-903 | Heatmap | Could | P2 |
| FR-904 | Career roadmap | Could | P3 |
| FR-905 | GitHub consistency | Could | P3 |
| FR-906 | Multi-agent orchestration | Should | P2 |

## 12. Acceptance test approach

- Labelled test sets: 50 resumes (parsing), 200 bullets (impact), 200 claims (evidence), 30 resume–job pairs (match), 100 bullets (rewrite safety). Each set is built and labelled before the feature is built. Labelling method is in the test plan.
- Determinism tests: rule-based checks run 10 times on fixed fixtures.
- Human review: a sample of AI outputs reviewed each sprint.
- Usability: 5 sessions per UI feature before release.
- Thresholds marked [A] are proposals to be confirmed after baseline measurement.
