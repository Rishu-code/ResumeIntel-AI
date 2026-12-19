# ResumeIntel AI — User Journeys

Status: Planning. Date: 2026-12-19.
Related: [PRODUCT_REQUIREMENTS.md](PRODUCT_REQUIREMENTS.md) · [FEATURE_REQUIREMENTS.md](FEATURE_REQUIREMENTS.md) · [SEO_STRATEGY.md](SEO_STRATEGY.md)

All journeys are hypotheses [A] until tested in user interviews and usability sessions. Persona references point to [PRODUCT_REQUIREMENTS.md](PRODUCT_REQUIREMENTS.md) §5.

Each journey lists: trigger, steps, success state, failure states, and the requirements it depends on.

---

## J1. Anonymous first score (entry from search)

- Persona: P1 Priya, P2 Marcus.
- Trigger: searches "free resume checker" or "software engineer ATS resume check" and lands on a role page.

Steps:
1. Lands on role checker page. Sees the upload zone and a one-line promise.
2. Uploads PDF or DOCX (or pastes text).
3. Sees progress for up to 15 s.
4. Sees overall score, three top issues, and a locked "full evidence" panel.
5. Chooses "See full evidence" → prompted to sign up.

Success: user sees a score and at least one specific issue before sign-up.
Failure states:
- Upload rejected (wrong type or size): clear message, format list, paste option.
- Parsing fails: message with paste fallback.
- Analysis timeout: retry button; no charge to any quota.

Depends on: FR-201, FR-203, FR-301, FR-701, FR-702.

## J2. Sign up and full analysis

- Persona: P1 Priya.
1. From J1 or the homepage, signs up with email and password.
2. Accepts the privacy notice (FR-102).
3. Lands on dashboard with the anonymous resume linked (if she chose to keep it).
4. Sees full analysis: each check with evidence highlighted in the resume text.
5. Reads one explanation and marks it as understood.

Success: user views evidence for at least 3 checks.
Failure states:
- Sign-up email not received: resend option; support link.
- Anonymous resume not linked: user is asked to re-upload; not silently dropped.

Depends on: FR-101, FR-102, FR-301, FR-702.

## J3. Match to a job description and fix gaps

- Persona: P1 Priya, P4 Daniel.
1. Pastes a job description into "Match a job".
2. Confirms the extracted role title and required skills.
3. Sees match score, matched items, and missing items with where each appears in the job text.
4. Filters missing items by importance.
5. For each missing item, chooses "I have this" (adds a prompt to write evidence) or "I don't have this" (no change).

Success: user has at least one missing item marked and one bullet changed.
Failure states:
- Job text too long: trimmed with a warning; user can edit.
- Low confidence match: system says so and suggests a more specific job text.

Depends on: FR-401, FR-402, FR-403.

## J4. Improve and re-score (the loop)

- Persona: P2 Marcus, P3 Aisha.
1. Opens the list of flagged bullets, ordered by score impact.
2. Reads a rewrite suggestion. Any number or tool not in the source is marked "needs your confirmation".
3. Edits, accepts, or rejects each suggestion.
4. Chooses "Save as new version and re-score".
5. Sees score change by category, with the changed bullets listed.

Success: a new version is saved; score change is explained by named changes.
Failure states:
- Suggestion includes unverified claim: user can report it; flagged for review.
- Re-score fails: previous version remains; user is told.

Depends on: FR-501, FR-502, FR-601.

## J5. Export and leave

1. Chooses "Export" on a version (DOCX or text).
2. Downloads file.
3. Optionally chooses "Delete my data" from settings, reads the list of what is deleted, confirms.

Success: file downloaded; deletion confirmed with a receipt and a date for completion (≤ 30 days).
Depends on: FR-103, FR-503.

## J6. Skill gap and roadmap (P3)

- Persona: P2 Marcus, P3 Aisha.
1. Sets a target role (picks from list or types one).
2. Sees skill gaps grouped as "in resume", "partly evidenced", "not evidenced".
3. Opens roadmap: ordered steps, each with a source link.
4. Marks a step started; it appears in the Career Improvement Loop goal.
5. Comes back after 2–4 weeks, uploads a new version, sees progress against the goal.

Success: roadmap step completed and new version re-scored toward goal.
Failure states:
- Target role not in taxonomy: free text accepted; mapped later.
- Source link broken: step flagged; alternative shown.

Depends on: FR-602, FR-802, FR-904.

## J7. GitHub consistency check (P3, opt-in)

- Persona: P4 Daniel.
1. Chooses "Connect GitHub" in settings; reads what is read (public repos, languages, names) and what is not.
2. Grants consent via OAuth.
3. Sees claims grouped: "found in public repos", "not found in public repos", "not checkable".
4. Can revoke access; cached data deleted within 24 h.

Success: user understands each finding and can reject it.
Failure states:
- No public repos: message; no conclusion drawn.
- Repo found but claim unclear: "not checkable", never "false".

Depends on: FR-905.

## J8. Coach batch review (P4, later)

- Persona: P5 Coach.
1. Creates a group, adds clients by invitation.
2. Uploads up to 30 resumes in one batch.
3. Sees a summary table: score, top issue, match to target roles.
4. Shares a read-only report link with a client (client must accept).

Depends on: later-phase requirements (not yet written).

## Journey-to-requirement map

| Journey | Phase | Key requirements |
|---|---|---|
| J1 Anonymous first score | P1 | FR-201, FR-203, FR-301, FR-701, FR-702 |
| J2 Sign up and analysis | P1 | FR-101, FR-102, FR-301 |
| J3 Job match | P1 | FR-401, FR-402, FR-403 |
| J4 Improve and loop | P1 | FR-501, FR-502, FR-601 |
| J5 Export and delete | P1 | FR-103, FR-503 |
| J6 Roadmap | P3 | FR-602, FR-802, FR-904 |
| J7 GitHub consistency | P3 | FR-905 |
| J8 Coach batch | P4 | to be specified |

## Validation plan

- Recruit 8–10 participants per persona group (P1–P4) from target channels. Method in a separate research plan [A].
- Test J1 and J2 first: they decide whether anonymous-first and sign-up gates are acceptable.
- Measure task completion, time to first score, and whether participants can explain one score item in their own words.
- Record every change to these journeys with the interview evidence that caused it.
