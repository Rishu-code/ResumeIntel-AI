# ResumeIntel AI — Product Requirements

**Tagline:** Analyze. Optimize. Upskill. Get Hired.
Status: Planning. No application code yet.
Date: 2026-12-19

Companion documents: [COMPETITOR_ANALYSIS.md](COMPETITOR_ANALYSIS.md), [USER_JOURNEYS.md](USER_JOURNEYS.md), [FEATURE_REQUIREMENTS.md](FEATURE_REQUIREMENTS.md), [SEO_STRATEGY.md](SEO_STRATEGY.md), [PROJECT_PLAN.md](PROJECT_PLAN.md), [RISK_ANALYSIS.md](RISK_ANALYSIS.md), [TASKS.md](../TASKS.md).

Labels used: **[V]** verified from competitor pages · **[A]** assumption, to be tested · **[D]** decision made in this document, can be changed.

## 1. Product vision

ResumeIntel AI helps job seekers see how a resume performs, understand why, fix it, and build the skills to get the next role. The product combines an explainable resume and ATS analysis with job matching, guided improvement, and a long-term career plan.

## 2. Problem statement

- Free resume checkers give a score but rarely say *why* a line is weak or *which* evidence supports a claim. [V] (see competitor analysis)
- Job seekers do not know which keywords a specific role needs. [A]
- Scores are not tied to a next action or a learning path. [A]
- Engineers and technical candidates have a proof gap: claims on the resume are not checked against public work such as GitHub. [A]

## 3. Goals and non-goals

### Goals (first release)
- G1. Score a resume against ATS-style checks, with each score item linked to the text that caused it.
- G2. Match a resume to a job description and show gaps.
- G3. Give concrete, applied rewrite suggestions the user accepts or rejects.
- G4. Keep a history so users can see improvement over time (the Career Improvement Loop).
- G5. Attract organic search traffic through public, role-specific checker pages.

### Non-goals (first release)
- NG1. No guarantee of interview or job outcome. Scores are indicators, not promises.
- NG2. No automated job applications.
- NG3. No resume builder with visual templates. Export of the improved text is enough for MVP.
- NG4. No recruiter-facing product.
- NG5. No LinkedIn or GitHub write access.
- NG6. No multi-language resumes in MVP. English only [D].

## 4. Target audiences

| Segment | Description | Priority |
|---|---|---|
| S1. Active job seekers | Applying now, want a fast check and fix | Primary |
| S2. Career changers | Need to map existing skills to a new role | Primary |
| S3. Early-career and students | Limited experience, need guidance on framing | Secondary |
| S4. Technical candidates (software, data, DevOps) | Want proof-of-work consistency and role-specific keywords | Primary for MVP niche |
| S5. Career coaches and university career centres | Use the tool with clients or students | Later (B2B) |

## 5. User personas

Personas are hypotheses until validated with interviews. [A]

**P1. Priya — Active job seeker (software)**
- 3 years experience, applying to 20 roles a week, gets few responses.
- Needs: a score she can trust, clear keyword gaps for each job, fast edits.
- Frustration: free tools give a number and nothing else.

**P2. Marcus — Career changer (teacher to customer success)**
- No direct tech experience. Unsure how to describe transferable work.
- Needs: skill mapping, a learning path, and language that a recruiter understands.

**P3. Aisha — Final-year student (data analytics)**
- Little work history. Her projects are not framed as evidence.
- Needs: help with project bullets, a short roadmap of skills to add.

**P4. Daniel — Engineer with a GitHub profile**
- Resume says "led microservice migration". Wants to know whether his public code supports it.
- Needs: consistency checks between resume and public repos.

**P5. Coach — Career coach (later)**
- Works with 30 clients. Needs batch review and shareable reports.

## 6. Functional requirements (summary)

Full detail in [FEATURE_REQUIREMENTS.md](FEATURE_REQUIREMENTS.md). Each MVP feature has an ID (FR-xxx).

- Account and onboarding (sign-up, login, consent).
- Resume upload (PDF, DOCX) and paste.
- Parsing and structure extraction.
- ATS checks with per-item evidence.
- Resume score with category breakdown.
- Job description ingest and match.
- Rewrite suggestions (accept/reject).
- Resume versions and history.
- Public SEO checker pages (no login for the first score, [D]).
- Export improved text.

## 7. Non-functional requirements (summary)

Full detail in [FEATURE_REQUIREMENTS.md](FEATURE_REQUIREMENTS.md). Targets are proposals [A].

- Performance: a single resume analysis returns the first result in under 10 s at p50, and the full result in under 60 s at p95.
- Availability: 99.5% monthly for the web app in the first year.
- Security: encryption in transit (TLS) and at rest; least-privilege access; no resume content in logs.
- Privacy: user can delete the resume and all derived data; deletion completes within 30 days.
- Accessibility: WCAG 2.1 AA for the web app.
- SEO: public pages render server-side (Next.js SSR or SSG), with unique titles and meta descriptions.
- Cost control: per-user AI usage limits; LLM cost per analysis tracked.
- Observability: request tracing across API, workers and AI calls.

## 8. MVP scope

MVP = the smallest release that tests the core promise: "upload, understand, improve".

In scope:
1. Sign-up and login (email and password, Google sign-in optional [A]).
2. Resume upload (PDF, DOCX) and paste.
3. Explainable ATS analysis with evidence links.
4. Resume score (overall and per category).
5. Job description match with keyword gaps.
6. Rewrite suggestions for weak bullets (accept/reject).
7. Resume version history and score trend.
8. Two public role-specific checker pages as SEO pilots [A].
9. Account data export and delete.

Out of MVP: Resume Digital Twin, heatmap, multi-agent orchestration beyond a single pipeline, GitHub consistency, career roadmaps with course recommendations, coach tools, mobile app.

## 9. Advanced features (post-MVP)

Ordered by expected value and risk. Each needs validation before build.

- Resume Digital Twin — structured, editable model of the resume. (Phase 2)
- Resume Evidence Checker — verifies each claim has evidence in the text (metric, scope, outcome). (Phase 2)
- Interactive Resume Heatmap — shows which sections drive the score and which bullets lack impact. (Phase 2)
- Personalized career roadmaps — skill gaps to a target role with learning paths. (Phase 3)
- Resume-to-GitHub consistency analysis — compares claims to public repos, with user consent. (Phase 3, high risk)
- Multi-agent AI pipeline — separate agents for parsing, scoring, matching, rewriting, and critique. (Phase 2, architecture decision)
- Career Improvement Loop — re-analysis cycles tied to a goal, with measured progress. (Phase 3)
- SEO-friendly role-specific tools — one working checker per role family. (Phase 2, starting in MVP as pilots)
- Coach and batch tools. (Phase 4)

## 10. Differentiators

Status values: **Claimed** (product intent), **Verified-absent** (not seen on competitor pages; still needs a dated market search), **Partly overlapping**.

| Differentiator | Status | Measurable test |
|---|---|---|
| Explainable ATS scoring | Partly overlapping. Make it evidence-level. | Every score line links to the text span that caused it (100% of items in test set). |
| Resume Digital Twin | Claimed. Not seen on 10 competitor pages. | Users edit the twin and see the change reflected in score in under 5 s. |
| Resume Evidence Checker | Partly overlapping. | Precision of claim-evidence detection vs human labels ≥ 0.8 on a labelled set. |
| Interactive Resume Heatmap | Claimed. Not seen. | Users click a section and see its contribution; tested in usability sessions. |
| Multi-Agent AI | Internal design choice. Not a user claim. | Pipeline reruns only failing stage on error. |
| Personalized Career Roadmaps | Unverified. | Roadmap completion rate after 30 days. |
| Resume-to-GitHub consistency | Claimed. Not seen. | Matching precision on a labelled repo-to-claim set. |
| Career Improvement Loop | Unverified. | Repeat-use rate and score improvement over 3 cycles. |
| SEO-friendly role-specific tools | Partly overlapping. | Indexed pages and organic clicks per role page. |

**Rule:** no public claim of "only" or "first" until the dated market search in [COMPETITOR_ANALYSIS.md](COMPETITOR_ANALYSIS.md) section 7 is complete.

## 11. Key user journeys

See [USER_JOURNEYS.md](USER_JOURNEYS.md). Summary:
- J1. Anonymous first score (SEO entry).
- J2. Sign up and full analysis.
- J3. Match to a job description and fix gaps.
- J4. Improve and re-score (loop).
- J5. Skill gap and roadmap (Phase 3).

## 12. Unique selling propositions (proposed, to test)

1. "Every point in your score points to a line in your resume."
2. "See what this job needs, and what your resume is missing, in one view."
3. "Track whether your resume is getting better, not just what it scores today."
4. (Technical roles) "Check that your resume matches your public work."

Each is a hypothesis. Test in landing-page and interview research before use.

## 13. Success metrics (initial)

| Metric | Target (proposed) |
|---|---|
| First-score completion rate (anonymous) | ≥ 60% of started uploads |
| Sign-up conversion from first score | ≥ 8% |
| Users who re-analyse within 14 days | ≥ 30% |
| Accepted rewrite suggestions per analysis | ≥ 3 |
| Organic sessions to role pages, month 6 | Baseline set in month 1; target set after |
| Support tickets about wrong scores | < 2% of analyses |

All targets are [A] and will be set after a two-week baseline.

## 14. Assumptions and open questions

- Assumption: users accept an email sign-up before full analysis. Test in MVP.
- Assumption: evidence-linked scores are more useful than a number alone. Test in interviews.
- Open: which LLM tier and how much context per call (cost vs quality).
- Open: whether anonymous first score is allowed to store the resume (privacy trade-off).
- Open: GitHub consent model and scope.
- Open: pricing model (see [PROJECT_PLAN.md](PROJECT_PLAN.md)).

## 15. Out of scope for this document

Code, schema, API contracts, UI screens. These come after planning sign-off.
