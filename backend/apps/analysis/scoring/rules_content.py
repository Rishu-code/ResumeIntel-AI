"""Skills, experience, keyword relevance, achievement and completeness rules."""

from __future__ import annotations

import re
from collections import Counter

from apps.analysis.scoring.document import ResumeDocument
from apps.analysis.scoring.lexicons import (
    ACTION_VERBS,
    DEGREE,
    OUTCOME_VERBS,
    TOKEN,
    VAGUE_PATTERN,
    YEAR,
    YEAR_RANGE,
)
from apps.analysis.scoring.model import (
    JOB_ONLY,
    JobContext,
    Outcome,
    Severity,
    draft,
    ratio_points,
    rule,
)

SKILL_SPLIT = re.compile(r"[,;|\u2022\u00b7\t]+")
EXPERIENCE_BULLETS = ("experience", "projects")


def _skill_items(doc: ResumeDocument) -> list[str]:
    section = doc.section("skills")
    if section is None:
        return []
    items = [part.strip(" -*") for line in section.lines for part in SKILL_SPLIT.split(line)]
    return [item for item in items if item and len(item) <= 40]


def _mentions(text: str, term: str) -> bool:
    return re.search(rf"(?<![\w+#]){re.escape(term.lower())}(?![\w+#])", text.lower()) is not None


def _tokens(text: str) -> set[str]:
    return set(TOKEN.findall(text.lower()))


# ---- Skills -------------------------------------------------------------------------------


@rule(
    "skills.section_present",
    "skills",
    8,
    title="Skills section present",
    passed="A skills section is present.",
)
def skills_section_present(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    if doc.has_section("skills"):
        return Outcome(1.0)
    if doc.has_section("soft_skills"):
        return Outcome(
            0.5,
            (
                draft(
                    Severity.MEDIUM,
                    "Only soft skills are listed",
                    "Technical skills are the first thing skill checks look for.",
                    "Add a 'Skills' section listing your technical tools and languages you have "
                    "used.",
                ),
            ),
        )
    return Outcome(
        0.0,
        (
            draft(
                Severity.MEDIUM,
                "No skills section found",
                "Without a skills section, skill matching has little to work with.",
                "Add a 'Skills' section with the tools and languages you have used.",
            ),
        ),
    )


@rule(
    "skills.item_count",
    "skills",
    6,
    title="Skill list length",
    passed="The skill list has a reasonable length.",
)
def skills_item_count(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    if not doc.has_section("skills"):
        return Outcome(None, na_reason="No skills section.")
    count = len(_skill_items(doc))
    if 5 <= count <= 30:
        return Outcome(1.0)
    if 3 <= count <= 4 or 31 <= count <= 40:
        return Outcome(
            0.5,
            (
                draft(
                    Severity.LOW,
                    f"{count} skills listed",
                    "Very short or very long skill lists are less useful.",
                    "Keep the skills you can discuss in an interview.",
                ),
            ),
        )
    return Outcome(
        0.0,
        (
            draft(
                Severity.LOW,
                f"{count} skills listed",
                "Very short or very long skill lists are less useful.",
                "Keep the skills you can discuss in an interview.",
            ),
        ),
    )


@rule(
    "skills.duplicates",
    "skills",
    4,
    title="No duplicate skills",
    passed="No skill is listed twice.",
)
def skills_duplicates(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    items = [i.lower() for i in _skill_items(doc)]
    if not items:
        return Outcome(None, na_reason="No skills listed.")
    dupes = sorted(k for k, v in Counter(items).items() if v > 1)
    if not dupes:
        return Outcome(1.0)
    fraction = 0.5 if len(dupes) <= 2 else 0.0
    return Outcome(
        fraction,
        tuple(
            draft(
                Severity.LOW,
                f"Skill listed more than once: {d}",
                "Duplicate entries add length without adding information.",
                "Keep one entry per skill.",
                source=d,
            )
            for d in dupes[:5]
        ),
    )


@rule(
    "skills.required_coverage",
    "skills",
    12,
    title="Required skills present",
    passed="All linked required skills appear in the resume.",
    modes=JOB_ONLY,
)
def skills_required_coverage(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    required = job.required_skills if job else ()
    if not required:
        return Outcome(None, na_reason="The job lists no linked required skills.")
    missing = [s for s in required if not _mentions(doc.text, s)]
    drafts = tuple(
        draft(
            Severity.HIGH,
            f"Required skill not found: {s}",
            "This skill is marked as required by the job description.",
            "Add it only if you have used it, and show where (project or role). Do not list "
            "skills you do not have.",
            source=s,
        )
        for s in missing[:5]
    )
    return Outcome((len(required) - len(missing)) / len(required), drafts)


@rule(
    "skills.optional_coverage",
    "skills",
    4,
    title="Preferred skills present",
    passed="All linked preferred skills appear in the resume.",
    modes=JOB_ONLY,
)
def skills_optional_coverage(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    optional = job.optional_skills if job else ()
    if not optional:
        return Outcome(None, na_reason="The job lists no linked preferred skills.")
    missing = [s for s in optional if not _mentions(doc.text, s)]
    drafts = tuple(
        draft(
            Severity.LOW,
            f"Preferred skill not found: {s}",
            "The job description lists this as preferred.",
            "Add it only if it is accurate.",
            source=s,
        )
        for s in missing[:5]
    )
    return Outcome((len(optional) - len(missing)) / len(optional), drafts)


# ---- Experience ---------------------------------------------------------------------------


@rule(
    "experience.section_present",
    "experience",
    8,
    title="Experience section present",
    passed="An experience section is present.",
)
def experience_section_present(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    if doc.has_section("experience"):
        return Outcome(1.0)
    if doc.has_section("projects"):
        return Outcome(
            0.5,
            (
                draft(
                    Severity.MEDIUM,
                    "No experience section; projects only",
                    "Reviewers look for work history first.",
                    "If you have work or internship experience, add an 'Experience' section.",
                ),
            ),
        )
    return Outcome(
        0.0,
        (
            draft(
                Severity.HIGH,
                "No experience section found",
                "Work history is a core part of most resume reviews.",
                "Add an 'Experience' section with your roles, dates and responsibilities.",
            ),
        ),
    )


@rule(
    "experience.action_verbs",
    "experience",
    6,
    title="Bullets start with action verbs",
    passed="Most bullets start with an action verb.",
)
def experience_action_verbs(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    bullets = doc.bullets(EXPERIENCE_BULLETS)
    if not bullets:
        return Outcome(None, na_reason="No experience or project bullets.")

    def first_word(text: str) -> str:
        words = re.findall(r"[A-Za-z]+", text)
        return words[0].lower() if words else ""

    missing = [b for b in bullets if first_word(b.text) not in ACTION_VERBS]
    share = (len(bullets) - len(missing)) / len(bullets)
    fraction = ratio_points(share, ((0.7, 1.0), (0.4, 0.5)))
    drafts = tuple(
        draft(
            Severity.LOW,
            "Bullet does not start with an action verb",
            "Action verbs make each contribution clear.",
            "Start with a specific verb such as 'Built', 'Reduced' or 'Led'.",
            source=b.text,
            ref=b.ref,
            section=b.kind,
        )
        for b in missing[:5]
    )
    return Outcome(fraction, drafts)


@rule(
    "experience.vague_statements",
    "experience",
    6,
    title="Specific statements",
    passed="No vague phrasing was found in bullets.",
    confidence="medium",
)
def experience_vague(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    bullets = doc.bullets(("experience", "projects", "achievements"))
    if not bullets:
        return Outcome(None, na_reason="No bullets to check.")
    hits = [(b, VAGUE_PATTERN.search(b.text)) for b in bullets]
    hits = [(b, m) for b, m in hits if m]
    share = len(hits) / len(bullets)
    fraction = ratio_points(1 - share, ((0.9, 1.0), (0.75, 0.5)))
    drafts = tuple(
        draft(
            Severity.MEDIUM,
            f"Vague phrase: '{m.group(0)}'",
            "Vague wording does not say what was done or achieved.",
            "Name the specific task, tool or result instead.",
            source=b.text,
            ref=b.ref,
            section=b.kind,
        )
        for b, m in hits[:5]
    )
    return Outcome(fraction, drafts)


@rule(
    "experience.date_ranges",
    "experience",
    6,
    title="Dated roles with ranges",
    passed="Roles have start and end date ranges.",
    confidence="medium",
)
def experience_date_ranges(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    section = doc.section("experience")
    if section is None or not section.lines:
        return Outcome(None, na_reason="No experience section.")
    text = section.text
    ranges = YEAR_RANGE.findall(text)
    inverted = [(a, b) for a, b in ranges if b.isdigit() and int(b) < int(a)]
    if inverted:
        drafts = tuple(
            draft(
                Severity.HIGH,
                f"Date range ends before it starts: {a}-{b}",
                "An end year earlier than the start year is inconsistent.",
                "Check and correct the dates.",
                source=f"{a}-{b}",
                ref=section.ref,
                section="experience",
            )
            for a, b in inverted[:5]
        )
        return Outcome(0.0, drafts)
    if ranges:
        return Outcome(1.0)
    if YEAR.search(text):
        return Outcome(
            0.5,
            (
                draft(
                    Severity.MEDIUM,
                    "Roles show a single year, not a range",
                    "Start and end dates let reviewers judge the length of each role.",
                    "Add start and end months or years for each role.",
                ),
            ),
        )
    return Outcome(
        0.0,
        (
            draft(
                Severity.HIGH,
                "No dates in the experience section",
                "Roles without dates are hard to place in time.",
                "Add start and end dates to every role.",
            ),
        ),
    )


@rule(
    "experience.repetitive_openers",
    "experience",
    4,
    title="Varied bullet openers",
    passed="Bullet openers vary.",
    confidence="medium",
)
def experience_openers(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    bullets = doc.bullets(EXPERIENCE_BULLETS)
    if len(bullets) < 4:
        return Outcome(None, na_reason="Fewer than four bullets.")
    openers = Counter((re.findall(r"[A-Za-z]+", b.text) or [""])[0].lower() for b in bullets)
    word, count = openers.most_common(1)[0]
    if count >= 3 and count / len(bullets) >= 0.5:
        return Outcome(
            0.5,
            (
                draft(
                    Severity.LOW,
                    f"{count} bullets start with '{word}'",
                    "Repeated openers make experience sound uniform.",
                    "Vary the verbs to describe different actions.",
                ),
            ),
        )
    return Outcome(1.0)


@rule(
    "experience.depth",
    "experience",
    4,
    title="Bullets under experience",
    passed="Experience has several bullets.",
)
def experience_depth(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    if not doc.has_section("experience"):
        return Outcome(None, na_reason="No experience section.")
    count = len(doc.bullets(("experience",)))
    if count >= 3:
        return Outcome(1.0)
    if count >= 1:
        return Outcome(
            0.5,
            (
                draft(
                    Severity.LOW,
                    f"Only {count} experience bullet(s)",
                    "Few bullets give reviewers little to assess.",
                    "Describe the main responsibilities and results for each role.",
                ),
            ),
        )
    return Outcome(
        0.0,
        (
            draft(
                Severity.MEDIUM,
                "No bullet points under experience",
                "Experience without bullets is hard to scan.",
                "Describe each role in short bullet points.",
            ),
        ),
    )


@rule(
    "experience.job_relevance",
    "experience",
    8,
    title="Experience matches the job",
    passed="Experience covers most job terms.",
    modes=JOB_ONLY,
    confidence="medium",
)
def experience_job_relevance(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    section = doc.section("experience")
    if job is None or not job.terms or section is None:
        return Outcome(None, na_reason="Needs a job description and an experience section.")
    tokens = _tokens(section.text)
    missing = [t for t in job.terms if t not in tokens]
    coverage = (len(job.terms) - len(missing)) / len(job.terms)
    fraction = ratio_points(coverage, ((0.5, 1.0), (0.3, 0.5), (0.15, 0.25)))
    drafts = ()
    if fraction < 1:
        drafts = (
            draft(
                Severity.MEDIUM,
                "Experience does not mention: " + ", ".join(missing[:5]),
                "These job terms are absent from the experience section.",
                "Only add these if you have done this work; otherwise leave them out.",
                ref=section.ref,
                section="experience",
            ),
        )
    return Outcome(fraction, drafts)


# ---- Keywords (job only) -----------------------------------------------------------------


@rule(
    "keywords.job_term_coverage",
    "keywords",
    10,
    title="Job keywords present",
    passed="Most job keywords appear in the resume.",
    modes=JOB_ONLY,
    confidence="medium",
)
def keyword_coverage(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    if job is None or not job.terms:
        return Outcome(None, na_reason="No job terms extracted.")
    tokens = _tokens(doc.text)
    missing = [t for t in job.terms if t not in tokens]
    coverage = (len(job.terms) - len(missing)) / len(job.terms)
    fraction = ratio_points(coverage, ((0.6, 1.0), (0.4, 0.5), (0.2, 0.25)))
    drafts = (
        tuple(
            draft(
                Severity.MEDIUM,
                f"Job keyword not found: {t}",
                "This term appears often in the job description.",
                "Use it only where it accurately describes your work.",
                source=t,
            )
            for t in missing[:5]
        )
        if fraction < 1
        else ()
    )
    return Outcome(fraction, drafts)


@rule(
    "keywords.title_match",
    "keywords",
    5,
    title="Job title words present",
    passed="Job title words appear in the summary or experience.",
    modes=JOB_ONLY,
    confidence="medium",
)
def title_match(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    if job is None or not job.title_terms:
        return Outcome(None, na_reason="No job title terms.")
    parts = [
        s.text for s in doc.sections if s.kind in {"summary", "objective", "experience"} and s.lines
    ]
    if not parts:
        return Outcome(None, na_reason="No summary or experience section to compare.")
    tokens = _tokens("\n".join(parts))
    missing = [t for t in job.title_terms if t not in tokens]
    coverage = (len(job.title_terms) - len(missing)) / len(job.title_terms)
    fraction = ratio_points(coverage, ((0.5, 1.0), (0.25, 0.5)))
    drafts = (
        (
            draft(
                Severity.LOW,
                "Job title words missing: " + ", ".join(missing),
                "The role name is not reflected in the summary or experience.",
                "If accurate, reflect your relevant titles or experience in the summary.",
            ),
        )
        if fraction < 1
        else ()
    )
    return Outcome(fraction, drafts)


# ---- Achievements ------------------------------------------------------------------------


def _has_number(text: str) -> bool:
    return re.search(r"\d", YEAR.sub("", text)) is not None


@rule(
    "achievements.quantified",
    "achievements",
    10,
    title="Quantified achievements",
    passed="Many bullets include measurable results.",
)
def quantified(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    bullets = doc.bullets()
    if not bullets:
        return Outcome(None, na_reason="No bullets to check.")
    plain = [b for b in bullets if not _has_number(b.text)]
    share = (len(bullets) - len(plain)) / len(bullets)
    fraction = ratio_points(share, ((0.4, 1.0), (0.2, 0.5), (0.01, 0.25)))
    drafts = (
        tuple(
            draft(
                Severity.LOW,
                "Bullet has no measurable result",
                "A number such as a count, percentage or time saved shows the scale of the result.",
                "Add a figure you can support (for example a count or percentage). Do not "
                "estimate numbers you cannot back up.",
                source=b.text,
                ref=b.ref,
                section=b.kind,
            )
            for b in plain[:5]
        )
        if fraction < 1
        else ()
    )
    return Outcome(fraction, drafts)


@rule(
    "achievements.outcome_verbs",
    "achievements",
    5,
    title="Outcome-focused bullets",
    passed="Bullets describe outcomes.",
)
def outcome_verbs(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    bullets = doc.bullets()
    if not bullets:
        return Outcome(None, na_reason="No bullets to check.")
    hits = sum(1 for b in bullets if _tokens(b.text) & OUTCOME_VERBS)
    share = hits / len(bullets)
    fraction = ratio_points(share, ((0.3, 1.0), (0.1, 0.5)))
    drafts = (
        (
            draft(
                Severity.LOW,
                "Few bullets describe outcomes",
                "Bullets that say what changed read as stronger achievements.",
                "Where accurate, say what improved, grew or was saved.",
            ),
        )
        if fraction < 1
        else ()
    )
    return Outcome(fraction, drafts)


@rule(
    "achievements.section",
    "achievements",
    5,
    title="Achievements visible",
    passed="Achievements are listed or shown as measurable results.",
)
def achievements_section(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    if doc.has_section("achievements"):
        return Outcome(1.0)
    bullets = doc.bullets()
    if not bullets:
        return Outcome(None, na_reason="No bullets to check.")
    quantified_count = sum(1 for b in bullets if _has_number(b.text))
    if quantified_count >= 2:
        return Outcome(
            0.5,
            (
                draft(
                    Severity.LOW,
                    "No achievements section",
                    "Results are present in experience but not summarised separately.",
                    "Optional: add an 'Achievements' section for your strongest results.",
                ),
            ),
        )
    return Outcome(
        0.0,
        (
            draft(
                Severity.LOW,
                "No achievements or measurable results",
                "Reviewers look for evidence of impact.",
                "Describe what you achieved in each role, with figures where accurate.",
            ),
        ),
    )


# ---- Completeness ------------------------------------------------------------------------


@rule(
    "completeness.summary",
    "completeness",
    10,
    title="Professional summary",
    passed="A professional summary is present.",
)
def summary(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    section = doc.section("summary") or doc.section("objective")
    if section is None or not section.lines:
        return Outcome(
            0.0,
            (
                draft(
                    Severity.MEDIUM,
                    "No professional summary found",
                    "A short summary helps reviewers see role and strengths quickly.",
                    "Add 2-3 lines on your role, experience and strengths, using facts from your "
                    "resume.",
                ),
            ),
        )
    words = len(section.text.split())
    if words >= 25:
        return Outcome(1.0)
    return Outcome(
        0.5,
        (
            draft(
                Severity.LOW,
                f"Summary is short ({words} words)",
                "A very short summary says little.",
                "Expand it to two or three sentences of facts from your resume.",
            ),
        ),
    )


@rule(
    "completeness.education",
    "completeness",
    10,
    title="Education section",
    passed="An education section is present.",
)
def education(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    if doc.has_section("education"):
        return Outcome(1.0)
    return Outcome(
        0.0,
        (
            draft(
                Severity.HIGH,
                "No education section found",
                "Education is a standard part of most resumes.",
                "Add an 'Education' section, or state that it is not applicable.",
            ),
        ),
    )


@rule(
    "completeness.education_details",
    "completeness",
    5,
    title="Education details",
    passed="Education lists a qualification or dates.",
)
def education_details(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    section = doc.section("education")
    if section is None or not section.lines:
        return Outcome(None, na_reason="No education section.")
    if DEGREE.search(section.text) or YEAR.search(section.text):
        return Outcome(1.0)
    return Outcome(
        0.5,
        (
            draft(
                Severity.LOW,
                "Education lacks a qualification or dates",
                "Reviewers look for the qualification and the year.",
                "Add the degree or certificate name and the year completed.",
                ref=section.ref,
                section="education",
            ),
        ),
    )


@rule(
    "completeness.projects",
    "completeness",
    5,
    title="Project descriptions",
    passed="Project entries have descriptions.",
)
def project_descriptions(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    section = doc.section("projects")
    if section is None or not section.lines:
        return Outcome(None, na_reason="No projects section.")
    described = sum(1 for line in section.lines if len(line.split()) >= 8)
    if described / len(section.lines) >= 0.5:
        return Outcome(1.0)
    return Outcome(
        0.5,
        (
            draft(
                Severity.LOW,
                "Project entries lack descriptions",
                "Short project titles do not explain the work or the outcome.",
                "Describe what each project does, the tools used and the result.",
                ref=section.ref,
                section="projects",
            ),
        ),
    )
