# ResumeIntel AI — Risk Analysis

Status: Planning. Date: 2026-12-19.
Related: [PROJECT_PLAN.md](PROJECT_PLAN.md) · [PRODUCT_REQUIREMENTS.md](PRODUCT_REQUIREMENTS.md) · [SEO_STRATEGY.md](SEO_STRATEGY.md) · [TASKS.md](../TASKS.md)

Scoring: Likelihood (L) and Impact (I) on 1–5. Score = L × I. Scores ≥ 12 need a named mitigation owner before Phase 1.

Labels: [V] verified from competitor pages · [A] assumption · [I] inferred.

## 1. Register

| ID | Risk | Type | L | I | Score | Mitigation | Owner (proposed) |
|---|---|---|---|---|---|---|---|
| R-01 | Resume data is personal and sensitive; a breach or misuse harms users and the company | Privacy/security | 3 | 5 | 15 | Encryption at rest and in transit; retention limits; no resume text in logs; deletion tests; privacy review before beta | Tech lead |
| R-02 | Privacy law exposure (GDPR, UK GDPR, state privacy laws, depending on launch markets) | Legal | 3 | 4 | 12 | Legal review of notices and processors; data processing agreement with Gemini provider; document lawful basis | Product owner + legal |
| R-03 | AI rewrites invent facts (metrics, employers, tools) | Product/trust | 4 | 5 | 20 | Fabrication check rules; "needs your confirmation" marking; critic node; test set of 100 bullets; no auto-apply | AI engineer |
| R-04 | Scores are read as guarantees; user blames product for rejection | Legal/reputation | 4 | 4 | 16 | Clear disclaimers; no outcome claims; explain what is checked and not checked | Product owner |
| R-05 | ATS is not one standard; "ATS score" may mislead | Product/credibility | 4 | 3 | 12 | Describe as ATS-style checks; publish check list and limits | Product owner |
| R-06 | Competitive differentiation weaker than assumed; differentiators already exist | Business | 3 | 4 | 12 | Dated market search before any "unique" claim; test each differentiator with users | Product owner |
| R-07 | Incumbent free tools dominate the head search term | Business/SEO | 5 | 3 | 15 | Role-specific pages; long-tail focus; measure early; do not rely on head term alone | SEO specialist |
| R-08 | LLM cost per analysis higher than budget | Financial | 3 | 4 | 12 | Cost model in staging; caching; smaller model for simple checks; per-user limits | AI engineer |
| R-09 | Gemini API changes, rate limits, or outages | Technical/vendor | 3 | 4 | 12 | Provider abstraction in LangChain; retry with backoff; degraded mode (rules-only results) | Backend lead |
| R-10 | Parsing quality poor on design-heavy PDFs and multi-column layouts | Technical | 4 | 4 | 16 | Test set of mixed templates; paste fallback; clear failure message; scanned-PDF notice | Backend engineer |
| R-11 | Evaluation sets too small or biased (labels by one person) | Quality | 3 | 3 | 9 | Two labellers, agreement measure; diverse sample across roles and regions | AI engineer |
| R-12 | GitHub consistency feature misread as fraud accusation | Legal/reputation | 3 | 5 | 15 | Neutral wording; opt-in; consent revocation; legal review before build; cut if review fails | Product owner |
| R-13 | GitHub OAuth scope exceeds what is needed | Security | 2 | 4 | 8 | Least-privilege scopes; public data only; scope review | Tech lead |
| R-14 | Scope creep from advanced differentiators into MVP | Delivery | 4 | 4 | 16 | MoSCoW list frozen for MVP; change control in PROJECT_PLAN §12 | Product owner |
| R-15 | Multi-agent design adds complexity and latency before value is proven | Technical | 4 | 3 | 12 | Start with a single LangGraph pipeline; add agents only with evaluation evidence | Tech lead |
| R-16 | Celery/Redis failures lose analysis jobs | Technical | 3 | 3 | 9 | Retries; job state in PostgreSQL; idempotent tasks; monitoring | Backend engineer |
| R-17 | Thin role pages penalised as low quality | SEO | 3 | 3 | 9 | Real tool on each page; original content; limit page count to what is maintained | SEO specialist |
| R-18 | Trademark and comparison content risk (competitor names in copy) | Legal | 3 | 3 | 9 | Legal review of comparison pages; factual, dated claims only | Product owner |
| R-19 | Copying competitor text, statistics, or scoring criteria | Legal/ethics | 2 | 4 | 8 | Original content policy; no competitor copy; scoring formula is ours | Product owner |
| R-20 | Users upload someone else's resume or sensitive content in error | Privacy | 2 | 3 | 6 | Consent notice; clear deletion; no public sharing of results | Product owner |
| R-21 | Team capacity: AI, SEO, and backend skills are scarce | Delivery | 3 | 4 | 12 | Hire or contract early; reduce scope; Phase gates | Product owner |
| R-22 | Unverified competitor data leads to wrong decisions | Planning | 3 | 3 | 9 | Verification tags in documents; LiveCareer read pending; logged-in tests scheduled | Product owner |
| R-23 | Public results pages indexed with personal data | Privacy/SEO | 2 | 5 | 10 | noindex on result pages; robots rules; test in CI | Frontend engineer |
| R-24 | Free tier cost abuse (scripted uploads) | Financial/security | 3 | 3 | 9 | Rate limits; CAPTCHA on anonymous uploads [A]; daily caps | Backend engineer |

## 2. Top risks and actions

1. **R-03 AI fabrication (20).** Build the fabrication check and test set before any rewrite feature is shown to users. Gate: 0 fabricated metrics in the 100-bullet test.
2. **R-04 Guarantee perception (16) and R-05 ATS ambiguity (12).** Write the disclaimer and check list in Phase 0. Review with the product owner.
3. **R-10 Parsing quality (16).** Collect and label a parsing set in Phase 0. Measure before design of ingestion is final.
4. **R-14 Scope creep (16).** Freeze MVP scope at Phase 0 exit.
5. **R-07 Crowded SEO head term (15).** Commit to role pages and measure early. Do not plan revenue on the head term.
6. **R-01 Privacy and security (15).** Threat model and privacy review in Phase 0.
7. **R-12 GitHub misread as accusation (15).** Keep as Phase 3, legal review before any build.

## 3. Technical risks in detail

- **Gemini dependency.** Abstract the model behind LangChain interfaces. Keep prompts versioned. Store the model name and version with each result.
- **pgvector scale.** Fine for MVP volumes [A]. Monitor index size and query time; plan migration only if measured.
- **LangGraph state size.** Store large text in the database; pass references in graph state.
- **Parsing.** DOCX is more reliable than PDF. Show a warning when a PDF has no text layer.
- **Determinism.** Rule-based checks must be deterministic; LLM outputs are cached per resume version and prompt version to reduce variance.

## 4. Business risks in detail

- **Pricing.** Competitors charge around $29/month for Pro tiers [R]. Our price is unknown until cost is measured.
- **Channel.** SEO is slow; plan a paid and partnership channel test in Phase 1 [A].
- **Differentiation.** Explainable scoring is already partly present in the market (see [COMPETITOR_ANALYSIS.md](COMPETITOR_ANALYSIS.md) §7). The unique part must be proven with users.

## 5. Ethical and fairness risks

- Scores may disadvantage candidates with non-standard layouts, non-English names, career gaps, or non-linear careers. Mitigation: explain each check; avoid penalising gaps without context; test on diverse sample; no use of protected attributes.
- Job matching may reinforce narrow role definitions. Mitigation: show alternative titles and transferable skills.
- Career roadmaps can push users toward paid content. Mitigation: label sponsored content; show free options first.

## 6. Monitoring triggers

- Score complaints above 2% of analyses → review check logic.
- Fabrication flags above 0 in a sampled week → pause rewrite feature for that prompt version.
- Cost per analysis above budget for 3 days → review model and caching.
- Any privacy incident → follow incident process within 72 hours [A].

## 7. Open items

- Legal review (R-02, R-12, R-18): not started.
- Threat model (R-01): not started.
- Budget and team (R-21): not decided.
