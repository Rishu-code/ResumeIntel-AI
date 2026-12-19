# ResumeIntel AI — Competitor Analysis

Status: Planning. Date of observation: 2026-12-19.

## 0. How to read this document

Every finding is tagged:

- **[V] Verified** — read from the public page text, HTML title and headings on 2026-12-19 by one unauthenticated HTTP fetch. Verified means "the page said this when we read it", nothing more.
- **[R] Reported** — stated on the page, but the price, claim or behaviour was not independently tested (for example, a price shown on a pricing page, or a statistic).
- **[I] Inferred** — our reading of page structure or CTA placement. Not stated by the competitor.
- **[U] Unverified** — could not be checked. Nothing below is filled in from memory.

### Limits of this research

- Single fetch per page. No logged-in testing, so **gating (what is locked behind sign-up or payment) is unverified** for every tool, unless marked [V].
- Text and structure only. No screenshots, no mobile testing, no Lighthouse or Core Web Vitals run, no UI interaction.
- Markdown conversion in the fetch tool means heading levels are approximate.
- Ten pages were checked. "Not observed" means not seen on these ten pages. It does **not** mean competitors lack the feature.
- **LiveCareer (`/resume/check`) could not be read.** Both attempts timed out. Its row is blank on purpose.

## 1. Competitor set and observed facts

| # | Tool | URL | Fetch status |
|---|------|-----|--------------|
| 1 | Resume Worded | resumeworded.com/upload-resume.php | [V] read |
| 2 | Novoresume | novoresume.com/ats-resume-checker | [V] read |
| 3 | Resume.io | resume.io/resume-check | [V] read |
| 4 | LiveCareer | livecareer.com/resume/check | **[U] timed out, not read** |
| 5 | Resume Genius | resumegenius.com/resume-checker | [V] read |
| 6 | Rezi | rezi.ai/resume-scanner | [V] read |
| 7 | Toptal Resume | toptal.com/techresume/resume-checker | [V] read |
| 8 | Resume Builder | resumebuilder.com/ats-resume-checker/ | [V] read |
| 9 | MiniWebtool AI Resume/CV Analyzer | miniwebtool.com/ai-resume-cv-analyzer/ | [V] read |
| 10 | BeamJobs | beamjobs.com/resume-checker | [V] read |

### 1.1 Per-tool observations

**Resume Worded**
- [V] Title: "Score My Resume – Get a Free Resume Score". Score out of 100 "for free"; 30+ checks covering bullets, keywords, ATS readability, consistency, length, career level.
- [V] Upload: PDF or DOCX, max 2 MB, English only.
- [V] Bullet rewrite suggestions. Separate "Targeted Resume" and LinkedIn review tools are mentioned.
- [V] CTAs open a modal titled "Create a free account to continue" (email, password, Google, Facebook).
- [U] Whether results are shown before sign-up.
- [R] "100% privacy", Trustpilot 4.9/5 from 1,000+ reviews, "3x more interviews". Unsourced.

**Novoresume**
- [V] Title: "Free ATS Resume Checker & Scanner for 2026". 0–100 score across five areas: format and structure, job match, content quality, section organisation, technical elements.
- [V] Paste a job description to score against a target role.
- [V] "No sign-up required to see your score." Email requested for the full emailed report.
- [R] FAQ: free tool, 2 AI-tool uses per month for free users, 10 per month for Pro. Pro price not seen.
- [V] Visible "Log In" link.

**Resume.io**
- [V] Title: "Free AI ATS Resume Checker: Score & Grade". 16 checks: software readability, content strength, job-description match. Two stages (completeness, then match score).
- [V] Score bands: 80%+ "Nice job!", 60% "50/50", 40% "may not pass".
- [V] **Conflict on the page:** hero says "PDF & DOCX only (max 2MB)"; upload modal says "DOC, DOCX, or PDF (max 10MB)".
- [V] FAQ: "You will need to enter your email address to see your results." Email-gated results.
- [V] Premium templates and features mentioned as paid upgrades.

**LiveCareer**
- [U] Not read. Timed out twice. No features, gating or SEO data recorded.

**Resume Genius**
- [V] Title: "Free ATS Resume Checker: Get an Instant AI Resume Review". Meta description positions it as a free scan.
- [V] Upload: DOC, DOCX, PDF, HTML, RTF, TXT, max 5 MB.
- [V] Checks: ATS parsing, layout, keywords, spelling/grammar, per-section feedback (summary, skills, experience, education, header). Score compared against "others in our database".
- [V] No sign-up requirement stated; no paywall text visible.
- [I] "Build My Resume" CTA is the upsell path into the builder.
- [V] Body links to generators (summary, bullet points, skills). **No role or industry pages in the visible body.**

**Rezi**
- [V] Title: "Free ATS Resume Checker: Score and Fix Your Resume". 27 checks in four groups (Content 9, Format 5, Optimisation 2, Best practices 11). Score out of 100; 89+ "Excellent".
- [V] Upload: PDF or DOCX, max 2 MB. Pages, .doc and images rejected.
- [V] **Sign-up required to see the score.** Email must be confirmed.
- [R] Free plan: 23 checks, 1 resume, 3 PDF downloads. Pro: $29/month, adds 4 checks (pronouns, buzzwords, passive voice, filler words), unlimited resumes.
- [V] Role/industry example pages: software engineer, marketing assistant, engineer, project manager, banking, student, graphic designer, data analyst, nurse.
- [V] Links to a resume keyword scanner tool.
- [I] The "Scan my resume" button has `href="#"`, so the working path is the sign-up link.

**Toptal Resume**
- [V] Title: "Free ATS Resume Checker to Evaluate Your Resume". H1 "Free ATS Resume Score Checker".
- [V] Upload: PDF or DOCX, English only, max 5 MB. **Also takes a target job title** as input.
- [V] Output: ATS score, resume scores by category, role fit, keywords, achievements, writing. "Unlimited Resume Evaluations" claim.
- [R] Claims: 3.7M+ resumes analysed, 470,000+ interviews, 35,000+ companies served. Unsourced.
- [U] Sign-up requirement: the FAQ answer is blank in the extraction.
- [V] Footer links to pricing. No paywall text on the checker.
- [V] Cover-letter and role-specific example pages (software engineer, AI engineer, data analyst, DevOps, etc.).

**Resume Builder**
- [V] Title: "Free ATS Resume Checker: Get Your Score & Report". Output: readability, content and relevance, organisation.
- [V] Upload: DOC, DOCX, PDF, HTML, RTF, TXT, max 5 MB. Also a "Paste your resume" option.
- [V] No sign-up or price stated for the checker.
- [R] "Over 2M resumes already checked". Labels "Excellent"/"Good" appear static.
- [V] Page says "Last updated on November 11, 2026."
- [V] Nav has role/industry example pages (nursing, teacher, food service, etc.) and cover-letter pages by industry.

**MiniWebtool AI Resume/CV Analyzer**
- [V] Title: "AI Resume / CV Analyzer". Meta describes "structural checks with an AI review against a target role".
- [V] Upload: .txt, .docx, .pdf (FAQ also lists .md).
- [V] Instant ATS check is free and "runs in your browser". Full review: recruiter score with sub-scores (impact, fit, clarity, career story), keyword match against an optional job description, rewrites of weak bullets, downloadable improved resume.
- [V] **"No sign-up required."**
- [V] Full review uses one of "3 free AI credits daily". Sample reviews free. Premium upgrade offered.
- [V] Schema: WebApplication, price 0 USD. "Updated Sep 2026".
- [V] Links to related text tools; no role or industry landing pages.

**BeamJobs**
- [V] Title: "ATS Resume Checker: Get Your Free Resume Score". H1 "ATS Resume Checker: Get an Instant Resume Score".
- [V] Upload: PDF, TXT, DOCX, max 3 MB.
- [V] Score bands: 0–50 weak, 50–80 average, 80–100 strong. Checks formatting, missing keywords, readability.
- [V] "It's free to use." No paid tier mentioned.
- [I] CTAs go to a builder "begin" route behind a Login link. Sign-up likely needed to continue; not stated.
- [V] Role-specific example links (software engineer, teacher, customer service, nursing cover letters, etc.). Industry section has no industry-page links.
- [R] Byline dated July 2026; "5,568 resumes uploaded today" counter.

## 2. Comparison matrix

Legend: ✅ observed on page · ❌ not observed on page · ❓ unverified · — not applicable.
"Not observed" is limited to the ten pages read.

| Capability | Resume Worded | Novoresume | Resume.io | LiveCareer | Resume Genius | Rezi | Toptal | Resume Builder | MiniWebtool | BeamJobs |
|---|---|---|---|---|---|---|---|---|---|---|
| Free score shown | ✅ | ✅ | ✅ | ❓ | ✅ | ✅ (basic) | ✅ | ✅ | ✅ | ✅ |
| Sign-up to see score | ❓ (modal) | ❌ | ✅ (email) | ❓ | ❌ stated | ✅ | ❓ | ❌ stated | ❌ | ❓ |
| PDF | ✅ | ✅ | ✅ | ❓ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| DOCX | ✅ | ✅ | ✅ | ❓ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Paste text | ❌ | ❌ | ❌ | ❓ | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ |
| Job description / target role match | ❓ | ✅ | ✅ | ❓ | ❌ | ✅ (keyword) | ✅ (job title) | ❌ | ✅ | ❌ |
| Category sub-scores | ✅ | ✅ (5 areas) | ✅ (stages) | ❓ | ✅ (groups) | ✅ (4 groups) | ✅ | ✅ (3) | ✅ | ✅ (bands) |
| Per-check explanation | ✅ | ✅ | ✅ | ❓ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Bullet rewrites | ✅ | ❓ | ❓ | ❓ | ❓ | ❓ | ❌ | ❌ | ✅ (paid credits) | ❌ |
| Paid tier visible | ❓ | ✅ (AI uses) | ✅ | ❓ | ❓ | ✅ ($29/mo) | ❌ | ❌ | ✅ (premium) | ❌ |
| Role/industry landing pages linked | ❓ | ❌ | ❌ | ❓ | ❌ | ✅ | ✅ | ✅ | ❌ | ✅ |
| Resume builder upsell | ✅ (LinkedIn/targeted) | ✅ | ✅ | ❓ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| Cover letter tool linked | ✅ | ✅ | ✅ | ❓ | ❓ | ❌ | ✅ | ✅ | ✅ | ✅ |
| LinkedIn review | ✅ | ❌ | ❌ | ❓ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Multi-language | ❌ (EN only) | ❓ | ❓ | ❓ | ❓ | ❌ | ❌ (EN only) | ❓ | ❓ | ❓ |

Observed pricing: Rezi Pro $29/month [R]. Other prices not seen on checker pages.

## 3. Per-tool strengths and weaknesses

Strengths and weaknesses are based on the observed text above, not on user testing.

| Tool | Strengths | Weaknesses |
|---|---|---|
| Resume Worded | Large check set (30+); LinkedIn and targeted-resume tools; bullet rewrites | Account modal appears on the main CTA; English only; claims unsourced |
| Novoresume | No sign-up to see score; job-description match; five clear score areas | Only 2 free AI uses per month; email required for full report |
| Resume.io | 16 checks with clear bands; strong builder ecosystem | Conflicting upload limits on one page; email gate for results |
| LiveCareer | — (not read) | — (not read) |
| Resume Genius | Simple upload; broad file types; "compared to database" framing | No role or industry landing pages in body; sign-up not stated, but unverified |
| Rezi | Four check groups; role example pages; keyword scanner | Sign-up required; 2 MB limit; paid features for some checks |
| Toptal | Target job title input; category scores; brand trust | Sign-up unclear; English only; claims unsourced; blank FAQ answers in extraction |
| Resume Builder | Multiple file types and paste option; industry-specific example pages | No differentiated scoring detail on page; upsell heavy |
| MiniWebtool | Free instant check in browser; no sign-up; job-description match; rewrites | Full review limited to 3 credits per day; weak role/industry linking |
| BeamJobs | Clear score bands; free; role example pages | Sign-up path unclear; limited industry linking; 3 MB limit |

## 4. UI/UX observations

Text and structure only. Visual UI not reviewed.

- **Common pattern:** hero headline → upload zone → score → upsell to builder. Nine of ten pages use this funnel.
- **Gating patterns differ:** sign-up required before any result (Rezi); email required for results (Resume.io); sign-up not required (Novoresume, MiniWebtool, Resume Genius, Resume Builder, BeamJobs stated or implied).
- **Trust elements:** review counts and "resumes checked" counters are common (Resume Worded, Toptal, Resume Builder, BeamJobs). Most figures are unsourced.
- **Friction points seen:** conflicting limits (Resume.io), dead-end button (Rezi `href="#"`), modal sign-up gates (Resume Worded).
- **Not assessed:** mobile layout, accessibility, load speed, visual design.

## 5. Public SEO architecture observations

Based on titles, H1/H2 text, and visible internal links. Meta descriptions were mostly not visible in the extraction, so they are not compared.

- **Title pattern:** "Free ATS Resume Checker" or "Resume Checker" with "Free" first in most titles. Shared head term; differentiation is in the tail.
- **Role and industry pages:** present on Rezi, Toptal, Resume Builder, BeamJobs, and Resume.io (via examples). **Absent from the visible body of** Resume Genius, MiniWebtool, Novoresume's checker page (it links to a general examples hub). This is an opportunity: role-specific checker pages are not consistently built.
- **Cross-linking:** checker pages link to builder, templates, cover letters, and examples. Generic.
- **Freshness signals:** "Updated 2026" and "Last updated" labels appear on Novoresume, Resume Builder, and MiniWebtool.
- **Structured data:** MiniWebtool exposes WebApplication, FAQPage, BreadcrumbList schema. Others not checked.

## 6. Market opportunities

Opportunity statements are **assumptions** until tested with user research and keyword data.

1. **Explainable, evidence-level scoring.** Competitors show scores and category groups. None of the ten pages describe scoring down to the line or bullet with the evidence shown. [I] Opportunity to make each score traceable to the text that caused it.
2. **Job-specific fit, not generic scores.** Five of ten tools accept a job description or title. Most stop at keyword match. [I] Opportunity in gap analysis tied to a career path.
3. **Role-specific SEO pages with real tools.** Many competitors have role example pages, but few tie them to a working checker. [I] Opportunity for landing pages that run the tool for that role.
4. **Lower-friction free value.** Several tools require email or sign-up before results. [I] Opportunity: show a useful partial score without sign-up, and gate deeper analysis.
5. **Career continuity after the scan.** Competitors end at a rewrite or a builder upsell. [I] Opportunity for a roadmap and a re-scan loop.

## 7. Differentiators — verification status

The founder's proposed differentiators were checked against the ten pages above. The results below are **not proof of market uniqueness**. Searching patents, app stores, and product docs has not been done yet.

| Differentiator | Seen on any of the 10 pages? | Status | Notes |
|---|---|---|---|
| Explainable ATS scoring | Partly. Category sub-scores and check lists are common. | **Not unique as stated.** Refine to "evidence-linked, per-line explanations" and test that. | Toptal, Rezi, Novoresume all show breakdowns. |
| Resume Digital Twin | Not observed | Unverified | Needs market search |
| Resume Evidence Checker | Not observed as a named feature. Some tools check achievements or quantification. | Partly overlapping. Needs a sharper definition. | Toptal "Discover achievements"; Resume Worded bullet feedback |
| Interactive Resume Heatmap | Not observed | Unverified | Needs market search |
| Multi-Agent AI | Not observed (architecture is not visible from public pages) | Cannot be judged from the outside | Internal architecture claim, not a market claim |
| Personalized Career Roadmaps | Not observed as a checker feature. Some tools link to career pages. | Unverified | Possibly covered by career content sites |
| Resume-to-GitHub consistency | Not observed | Unverified | Few resume checkers target engineers this way; test |
| Career Improvement Loop | Partly. Re-scan appears on some tools. | Unverified | Define a measurable loop first |
| SEO-friendly role-specific tools | Partly. Role example pages are common; role-specific working tools are rare on the ten pages. | Partly differentiated | Test with SERP analysis |

**Rule for all future claims:** do not say "no one else does X" until a dated search covers at least: the ten sites above, the top 10 Google results for the target queries, the two or three largest app stores, and two product-review sites. Record the search date each time.

## 8. Actions

1. Retry LiveCareer, then fill its row. Do this before any "complete" statement.
2. Run a logged-in test on Resume Worded, Toptal, and Resume.io to confirm gating.
3. Record prices from pricing pages, not from checker copy.
4. Run keyword research for the target queries to test the SEO opportunities in section 5.
5. Run user interviews (see the user journeys document) to test the opportunity statements in section 6.

## 9. Sources

All sources are public pages read on 2026-12-19:

- https://resumeworded.com/upload-resume.php
- https://novoresume.com/ats-resume-checker
- https://resume.io/resume-check
- https://www.livecareer.com/resume/check (not read)
- https://resumegenius.com/resume-checker
- https://www.rezi.ai/resume-scanner
- https://www.toptal.com/techresume/resume-checker
- https://www.resumebuilder.com/ats-resume-checker/
- https://miniwebtool.com/ai-resume-cv-analyzer/
- https://www.beamjobs.com/resume-checker
