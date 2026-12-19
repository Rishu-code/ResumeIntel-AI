"""Unit tests for the deterministic scoring engine: each rule, boundaries, missing info and math."""

from __future__ import annotations

import pytest

from apps.analysis.scoring.config import DEFAULT_WEIGHTS, ScoringConfig, ScoringConfigError
from apps.analysis.scoring.document import ResumeDocument, build_document
from apps.analysis.scoring.engine import score_document
from apps.analysis.scoring.lexicons import DOUBLED_WORD
from apps.analysis.scoring.model import (
    CATEGORIES,
    MODE_GENERAL,
    MODE_JOB,
    RULES,
    JobContext,
    Outcome,
    Severity,
    rule,
)
from apps.analysis.scoring.registry import rules_for
from apps.analysis.scoring.relevance import build_job_context

STRONG = """Jane Doe
jane@example.com | +1 555 123 4567 | linkedin.com/in/janedoe

SUMMARY
Backend engineer with five years building Python services for finance teams, shipping reliable
APIs and mentoring junior developers across two product squads in a regulated environment.

EXPERIENCE
Acme Corp - Software Engineer Jan 2020 - Mar 2023
- Built payment APIs serving 2M requests per day, reducing latency by 30 percent.
- Led migration of billing jobs to Celery, cutting incidents by 40 percent.
- Designed data validation rules that saved 120 analyst hours each month.
- Optimized PostgreSQL queries, improving report generation time by 55%.
- Mentored three engineers through code reviews and onboarding plans.

EDUCATION
Bachelor of Science in Computer Science, 2019

SKILLS
Python, Django, PostgreSQL, Docker, Celery, Redis, Git
"""


def doc_of(text: str) -> ResumeDocument:
    return build_document(text)


def rule_outcome(code: str, text: str, job: JobContext | None = None) -> Outcome:
    target = next(r for r in RULES if r.code == code)
    return target.fn(doc_of(text), job)


def job(**overrides: object) -> JobContext:
    values: dict[str, object] = {
        "title": "Python Developer",
        "terms": ("python", "django", "postgresql", "docker"),
        "required_skills": ("Python", "Django"),
        "optional_skills": ("Redis",),
        "title_terms": ("python", "developer"),
    }
    values.update(overrides)
    return JobContext(**values)  # type: ignore[arg-type]


# ---- Registry and configuration ---------------------------------------------------------


def test_every_rule_points_to_a_known_category_and_mode() -> None:
    codes = [r.code for r in RULES]
    assert len(codes) == len(set(codes))
    assert {r.category for r in RULES} <= set(CATEGORIES)
    assert all(r.modes and r.modes <= {MODE_JOB, MODE_GENERAL} for r in RULES)


def test_every_category_has_at_least_one_rule_in_job_mode() -> None:
    covered = {r.category for r in rules_for(MODE_JOB)}
    assert covered == set(CATEGORIES)


@pytest.mark.parametrize("mode", [MODE_JOB, MODE_GENERAL])
def test_default_weights_sum_to_100(mode: str) -> None:
    assert sum(DEFAULT_WEIGHTS[mode].values()) == 100


def test_job_weights_match_published_rubric() -> None:
    weights = DEFAULT_WEIGHTS[MODE_JOB]
    assert weights["ats_compatibility"] == 20
    assert weights["skills"] == 20
    assert weights["experience"] == 15
    assert weights["keywords"] == 15
    assert weights["achievements"] == 10
    assert weights["formatting"] == 10
    assert weights["grammar"] == 5
    assert weights["completeness"] == 5


def test_weights_not_summing_to_100_are_rejected() -> None:
    bad = {
        MODE_JOB: {**DEFAULT_WEIGHTS[MODE_JOB], "grammar": 6},
        MODE_GENERAL: DEFAULT_WEIGHTS[MODE_GENERAL],
    }
    with pytest.raises(ScoringConfigError, match="sum to 100"):
        ScoringConfig(weights=bad)


def test_negative_and_unknown_weights_are_rejected() -> None:
    negative = {
        MODE_JOB: {**DEFAULT_WEIGHTS[MODE_JOB], "grammar": -5, "formatting": 15},
        MODE_GENERAL: DEFAULT_WEIGHTS[MODE_GENERAL],
    }
    with pytest.raises(ScoringConfigError, match="negative"):
        ScoringConfig(weights=negative)
    unknown = {
        MODE_JOB: {**DEFAULT_WEIGHTS[MODE_JOB], "vibes": 5, "grammar": 0},
        MODE_GENERAL: DEFAULT_WEIGHTS[MODE_GENERAL],
    }
    with pytest.raises(ScoringConfigError, match="Unknown categories"):
        ScoringConfig(weights=unknown)


def test_duplicate_rule_code_is_refused() -> None:
    with pytest.raises(RuntimeError, match="Duplicate"):
        rule("ats.machine_readable_text", "ats_compatibility", 1, title="x", passed="x")(
            lambda d, j: Outcome(1.0)
        )


def test_unknown_category_is_refused() -> None:
    with pytest.raises(RuntimeError, match="Unknown category"):
        rule("tmp.bad_category", "nope", 1, title="x", passed="x")(lambda d, j: Outcome(1.0))


# ---- ATS compatibility -------------------------------------------------------------------


def test_machine_readable_boundaries() -> None:
    assert rule_outcome("ats.machine_readable_text", "word " * 150).fraction == 1.0
    assert rule_outcome("ats.machine_readable_text", "word " * 149).fraction == 0.5
    assert rule_outcome("ats.machine_readable_text", "word " * 50).fraction == 0.5
    assert rule_outcome("ats.machine_readable_text", "word " * 49).fraction == 0.0
    empty = rule_outcome("ats.machine_readable_text", "   ")
    assert empty.fraction == 0.0
    assert empty.drafts[0].severity == Severity.CRITICAL


def test_standard_headings_fraction_counts_required_sections() -> None:
    assert rule_outcome("ats.standard_headings", STRONG).fraction == 1.0
    only_experience = "EXPERIENCE\n- Built things with care and attention to detail every day."
    outcome = rule_outcome("ats.standard_headings", only_experience)
    assert outcome.fraction == pytest.approx(1 / 3)
    assert {d.message for d in outcome.drafts} == {
        "No 'Education' heading found",
        "No 'Skills' heading found",
    }


def test_contact_info_weights_email_phone_and_link() -> None:
    full = rule_outcome("ats.contact_info", "jane@example.com +1 555 123 4567 linkedin.com/in/jane")
    assert full.fraction == 1.0
    no_email = rule_outcome("ats.contact_info", "+1 555 123 4567 linkedin.com/in/jane")
    assert no_email.fraction == pytest.approx(0.6)
    assert no_email.drafts[0].severity == Severity.HIGH
    nothing = rule_outcome("ats.contact_info", "Nothing useful here at all")
    assert nothing.fraction == 0.0
    assert len(nothing.drafts) == 3


def test_tables_detected_by_pipes_and_tabs() -> None:
    assert rule_outcome("ats.tables_and_graphics", "Plain text only\nMore text").fraction == 1.0
    one = rule_outcome("ats.tables_and_graphics", "Skill | Level | Years\nPython")
    assert one.fraction == 0.5
    many = rule_outcome("ats.tables_and_graphics", "a | b | c\nd | e | f\ng | h | i")
    assert many.fraction == 0.0


def test_multi_column_layout_detected_from_wide_gaps() -> None:
    two_col = "\n".join(["Acme Corp          Python Developer"] * 5 + ["Plain line of text here"])
    outcome = rule_outcome("ats.multi_column_layout", two_col)
    assert outcome.fraction == 0.0
    assert outcome.drafts[0].severity == Severity.HIGH
    assert rule_outcome("ats.multi_column_layout", "one column\nanother line").fraction == 1.0


def test_special_characters_are_counted_but_letters_are_not() -> None:
    assert rule_outcome("ats.special_characters", "Café naïve résumé ★").fraction == 1.0
    symbols = " ".join(["★"] * 5)
    assert rule_outcome("ats.special_characters", symbols).fraction == 0.5
    assert rule_outcome("ats.special_characters", " ".join(["★"] * 12)).fraction == 0.0


def test_keyword_stuffing_thresholds_and_short_text() -> None:
    assert rule_outcome("ats.keyword_stuffing", STRONG).fraction == 1.0
    stuffed = "python " * 60
    assert rule_outcome("ats.keyword_stuffing", stuffed).fraction == 0.0
    assert rule_outcome("ats.keyword_stuffing", "python python").fraction is None


# ---- Skills -----------------------------------------------------------------------------


def test_skills_section_presence_levels() -> None:
    assert rule_outcome("skills.section_present", STRONG).fraction == 1.0
    assert rule_outcome("skills.section_present", "SOFT SKILLS\nCommunication").fraction == 0.5
    assert rule_outcome("skills.section_present", "EXPERIENCE\n- did a thing").fraction == 0.0


def test_skill_count_boundaries() -> None:
    def skills_with(n: int) -> str:
        return "SKILLS\n" + ", ".join(f"skill{i}" for i in range(n))

    assert rule_outcome("skills.item_count", skills_with(5)).fraction == 1.0
    assert rule_outcome("skills.item_count", skills_with(30)).fraction == 1.0
    assert rule_outcome("skills.item_count", skills_with(4)).fraction == 0.5
    assert rule_outcome("skills.item_count", skills_with(31)).fraction == 0.5
    assert rule_outcome("skills.item_count", skills_with(2)).fraction == 0.0
    assert rule_outcome("skills.item_count", "EXPERIENCE\n- x").fraction is None


def test_duplicate_skills_are_case_insensitive() -> None:
    assert rule_outcome("skills.duplicates", "SKILLS\nPython, python, SQL").fraction == 0.5
    assert rule_outcome("skills.duplicates", "SKILLS\nPython, SQL").fraction == 1.0
    assert rule_outcome("skills.duplicates", "EXPERIENCE\n- x").fraction is None


def test_required_skill_coverage_needs_linked_skills() -> None:
    assert rule_outcome("skills.required_coverage", STRONG, job()).fraction == 1.0
    partial = rule_outcome("skills.required_coverage", "Python only", job())
    assert partial.fraction == 0.5
    assert partial.drafts[0].severity == Severity.HIGH
    assert (
        rule_outcome("skills.required_coverage", STRONG, job(required_skills=())).fraction is None
    )
    assert rule_outcome("skills.required_coverage", STRONG, None).fraction is None


def test_optional_skill_coverage() -> None:
    assert rule_outcome("skills.optional_coverage", "Redis", job()).fraction == 1.0
    assert rule_outcome("skills.optional_coverage", "nothing", job()).fraction == 0.0


# ---- Experience --------------------------------------------------------------------------


def test_experience_section_presence_levels() -> None:
    assert rule_outcome("experience.section_present", STRONG).fraction == 1.0
    assert rule_outcome("experience.section_present", "PROJECTS\nA tool").fraction == 0.5
    assert rule_outcome("experience.section_present", "SKILLS\nPython").fraction == 0.0


def test_action_verb_ratio_thresholds() -> None:
    good = "EXPERIENCE\n- Built APIs\n- Led teams\n- Designed schemas\n- Shipped releases"
    assert rule_outcome("experience.action_verbs", good).fraction == 1.0
    mixed = "EXPERIENCE\n- Built APIs\n- Led teams\n- Thing happened here"
    assert rule_outcome("experience.action_verbs", mixed).fraction == 0.5
    mostly_bad = "EXPERIENCE\n- Built APIs\n- Helpful person\n- Thing happened here"
    assert rule_outcome("experience.action_verbs", mostly_bad).fraction == 0.0
    bad = "EXPERIENCE\n- Helpful person\n- Thing happened here\n- Another thing"
    assert rule_outcome("experience.action_verbs", bad).fraction == 0.0
    assert rule_outcome("experience.action_verbs", "SKILLS\nPython").fraction is None


def test_vague_statements_ratio_and_phrase() -> None:
    clean = "EXPERIENCE\n- Built payment APIs for billing.\n- Reduced incidents by 40 percent."
    assert rule_outcome("experience.vague_statements", clean).fraction == 1.0
    vague = (
        "EXPERIENCE\n- Responsible for various tasks in the team.\n- Built payment APIs for "
        "billing."
    )
    outcome = rule_outcome("experience.vague_statements", vague)
    assert outcome.fraction == 0.0
    assert "Responsible for" in outcome.drafts[0].message


def test_date_ranges_and_inverted_dates() -> None:
    assert rule_outcome("experience.date_ranges", STRONG).fraction == 1.0
    single = rule_outcome("experience.date_ranges", "EXPERIENCE\n- Built APIs in 2021")
    assert single.fraction == 0.5
    none = rule_outcome("experience.date_ranges", "EXPERIENCE\n- Built APIs")
    assert none.fraction == 0.0
    inverted = rule_outcome("experience.date_ranges", "EXPERIENCE\nAcme 2022 - 2019\n- Built APIs")
    assert inverted.fraction == 0.0
    assert inverted.drafts[0].severity == Severity.HIGH
    assert rule_outcome("experience.date_ranges", "SKILLS\nPython").fraction is None


def test_repetitive_openers_threshold() -> None:
    repeated = (
        "EXPERIENCE\n- Responsible for APIs\n- Responsible for jobs\n- Responsible for tests\n- "
        "Built billing"
    )
    assert rule_outcome("experience.repetitive_openers", repeated).fraction == 0.5
    assert rule_outcome("experience.repetitive_openers", STRONG).fraction == 1.0
    assert (
        rule_outcome("experience.repetitive_openers", "EXPERIENCE\n- a few bullets").fraction
        is None
    )


def test_experience_depth_levels() -> None:
    assert rule_outcome("experience.depth", STRONG).fraction == 1.0
    assert rule_outcome("experience.depth", "EXPERIENCE\n- Built a thing").fraction == 0.5
    assert rule_outcome("experience.depth", "EXPERIENCE\nTitle line only here").fraction == 0.0


def test_job_relevance_uses_experience_terms() -> None:
    relevant_text = "EXPERIENCE\n- Built Python services on Django with PostgreSQL and Docker"
    assert rule_outcome("experience.job_relevance", relevant_text, job()).fraction == 1.0
    weak = rule_outcome("experience.job_relevance", "EXPERIENCE\n- Built forms in Java", job())
    assert weak.fraction == 0.0
    assert weak.drafts[0].severity == Severity.MEDIUM
    assert rule_outcome("experience.job_relevance", STRONG, None).fraction is None


# ---- Keywords (job only) -----------------------------------------------------------------


def test_job_term_coverage_thresholds() -> None:
    terms = ("a1b", "c2d", "e3f", "g4h", "i5j")
    text = "a1b c2d e3f g4h i5j"
    assert rule_outcome("keywords.job_term_coverage", text, job(terms=terms)).fraction == 1.0
    assert rule_outcome("keywords.job_term_coverage", "a1b c2d", job(terms=terms)).fraction == 0.5
    assert rule_outcome("keywords.job_term_coverage", "a1b", job(terms=terms)).fraction == 0.25
    assert rule_outcome("keywords.job_term_coverage", "zzz", job(terms=terms)).fraction == 0.0
    assert rule_outcome("keywords.job_term_coverage", text, job(terms=())).fraction is None


def test_title_match_uses_summary_and_experience() -> None:
    assert (
        rule_outcome("keywords.title_match", "SUMMARY\nPython developer with focus", job()).fraction
        == 1.0
    )
    assert rule_outcome("keywords.title_match", "SKILLS\nPython developer", job()).fraction is None


# ---- Achievements ------------------------------------------------------------------------


def test_quantified_bullets_thresholds_and_years_ignored() -> None:
    assert rule_outcome("achievements.quantified", STRONG).fraction == 1.0
    years_only = "EXPERIENCE\n- Built APIs in 2021\n- Mentored people in 2022"
    assert rule_outcome("achievements.quantified", years_only).fraction == 0.0
    mixed = "EXPERIENCE\n- Built 3 services\n- Led team meetings\n- Cut costs\n- Wrote docs"
    assert rule_outcome("achievements.quantified", mixed).fraction == 0.5
    rare = (
        "EXPERIENCE\n- Built 3 services\n- Led team meetings\n- Cut costs\n- Wrote docs\n- Ran "
        "audits\n- Ran tests\n- Ran demos\n- Ran talks\n- Ran reviews\n- Ran drills"
    )
    assert rule_outcome("achievements.quantified", rare).fraction == 0.25
    assert rule_outcome("achievements.quantified", "SKILLS\nPython").fraction is None


def test_outcome_verbs_threshold() -> None:
    assert rule_outcome("achievements.outcome_verbs", STRONG).fraction == 1.0
    none = "EXPERIENCE\n- Attended meetings\n- Wrote notes\n- Sat in standups"
    assert rule_outcome("achievements.outcome_verbs", none).fraction == 0.0


def test_achievements_section_and_quantified_fallback() -> None:
    assert (
        rule_outcome("achievements.section", "ACHIEVEMENTS\nWon the regional hackathon").fraction
        == 1.0
    )
    assert rule_outcome("achievements.section", STRONG).fraction == 0.5
    assert (
        rule_outcome("achievements.section", "EXPERIENCE\n- Did a thing with care here").fraction
        == 0.0
    )


# ---- Formatting --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("words", "expected"),
    [(350, 1.0), (900, 1.0), (349, 0.5), (901, 0.5), (1100, 0.5), (249, 0.0), (1101, 0.0)],
)
def test_length_boundaries(words: int, expected: float) -> None:
    text = " ".join(["word"] * words)
    assert rule_outcome("fmt.length", text).fraction == expected


def test_date_format_consistency() -> None:
    assert rule_outcome("fmt.date_format", "Jan 2020 - Mar 2022 and Feb 2019").fraction == 1.0
    mixed = rule_outcome("fmt.date_format", "Jan 2020 and 03/2022")
    assert mixed.fraction == 0.5
    assert rule_outcome("fmt.date_format", "Worked in 2020 and 2021").fraction is None


def test_bullet_style_consistency() -> None:
    assert rule_outcome("fmt.bullet_style", "- one\n- two").fraction == 1.0
    assert rule_outcome("fmt.bullet_style", "- one\n* two").fraction == 0.5
    assert rule_outcome("fmt.bullet_style", "plain").fraction is None


def test_heading_style_consistency() -> None:
    assert rule_outcome("fmt.heading_style", "EXPERIENCE\nx\nEDUCATION\ny").fraction == 1.0
    assert rule_outcome("fmt.heading_style", "EXPERIENCE\nx\nEducation\ny").fraction == 0.5
    assert rule_outcome("fmt.heading_style", "EXPERIENCE\nx").fraction is None


def test_spacing_regularity() -> None:
    assert rule_outcome("fmt.spacing", "Plain text.").fraction == 1.0
    messy = "Name\n\n\n\nA\n\n\n\nB\n\n\n\nC\n\n\n\nD\n\n\n\n" + "x    y\n" * 10
    assert rule_outcome("fmt.spacing", messy).fraction == 0.0


# ---- Grammar -----------------------------------------------------------------------------


def test_doubled_words_are_found_but_that_is_allowed() -> None:
    assert DOUBLED_WORD.search("the the cat")
    assert rule_outcome("grammar.repeated_words", "the the cat").fraction == 0.5
    assert rule_outcome("grammar.repeated_words", "I know that that works").fraction == 1.0
    assert rule_outcome("grammar.repeated_words", "a b c").fraction == 1.0


def test_sentence_capitalisation_needs_three_sentences() -> None:
    lower = (
        "EXPERIENCE\n- built a payment api for billing teams\n- led a migration of billing "
        "jobs\n- designed a schema for analysts\n- Optimized a query"
    )
    outcome = rule_outcome("grammar.sentence_capitalisation", lower)
    assert outcome.fraction == 0.0
    assert rule_outcome("grammar.sentence_capitalisation", STRONG).fraction == 1.0
    assert (
        rule_outcome(
            "grammar.sentence_capitalisation", "EXPERIENCE\n- one bullet only here"
        ).fraction
        is None
    )


def test_spacing_punctuation_thresholds() -> None:
    assert (
        rule_outcome("grammar.spacing_punctuation", "Clean text, with punctuation.").fraction == 1.0
    )
    assert rule_outcome("grammar.spacing_punctuation", "word  word ,  x ,").fraction == 0.5


def test_first_person_in_bullets() -> None:
    assert rule_outcome("grammar.first_person", STRONG).fraction == 1.0
    assert (
        rule_outcome("grammar.first_person", "EXPERIENCE\n- I built things every day here").fraction
        == 0.0
    )
    assert rule_outcome("grammar.first_person", "SKILLS\nPython").fraction is None


# ---- Completeness ------------------------------------------------------------------------


def test_summary_levels() -> None:
    assert rule_outcome("completeness.summary", STRONG).fraction == 1.0
    assert rule_outcome("completeness.summary", "SUMMARY\nShort text.").fraction == 0.5
    assert rule_outcome("completeness.summary", "SKILLS\nPython").fraction == 0.0


def test_education_levels_and_details() -> None:
    assert rule_outcome("completeness.education", STRONG).fraction == 1.0
    assert rule_outcome("completeness.education", "SKILLS\nPython").fraction == 0.0
    assert rule_outcome("completeness.education_details", STRONG).fraction == 1.0
    assert (
        rule_outcome("completeness.education_details", "EDUCATION\nSchool of things").fraction
        == 0.5
    )
    assert rule_outcome("completeness.education_details", "SKILLS\nPython").fraction is None


def test_project_descriptions() -> None:
    described = (
        "PROJECTS\nA tool that parses resumes and scores them for recruiters to review quickly"
    )
    assert rule_outcome("completeness.projects", described).fraction == 1.0
    assert rule_outcome("completeness.projects", "PROJECTS\nTodo app").fraction == 0.5
    assert rule_outcome("completeness.projects", "SKILLS\nPython").fraction is None


# ---- Engine math -------------------------------------------------------------------------


def test_engine_scores_are_deterministic() -> None:
    first = score_document(doc_of(STRONG), job=job())
    second = score_document(doc_of(STRONG), job=job())
    assert first.overall == second.overall
    assert [f.issue_id for f in first.findings] == [f.issue_id for f in second.findings]


def test_overall_is_weighted_mean_of_category_scores() -> None:
    report = score_document(doc_of(STRONG), job=job())
    weights = DEFAULT_WEIGHTS[MODE_JOB]
    expected = sum(
        weights[c] * r.score
        for c, r in report.categories.items()
        if r.score is not None and weights[c] > 0
    )
    total = sum(
        weights[c] for c, r in report.categories.items() if r.score is not None and weights[c] > 0
    )
    assert report.overall_precise == pytest.approx(expected / total, abs=0.01)


def test_category_score_equals_earned_over_possible() -> None:
    report = score_document(doc_of(STRONG), job=job())
    for result in report.categories.values():
        if result.possible:
            assert result.score == pytest.approx(100 * result.earned / result.possible, abs=0.1)
            assert 0 <= result.score <= 100


def test_score_impacts_sum_to_points_lost() -> None:
    report = score_document(doc_of(STRONG + "\nSpecial ★★★★★★★★★★★★ text"), job=job())
    lost = 100 - report.overall_precise
    total_impact = sum(f.score_impact for f in report.findings)
    assert total_impact == pytest.approx(lost, abs=0.5)


def test_scores_are_within_bounds_for_empty_text() -> None:
    report = score_document(doc_of("   "), job=job())
    assert report.overall == 0
    assert report.categories["ats_compatibility"].score == 0.0
    assert report.confidence < 50
    assert [f.severity for f in report.issues] == [Severity.CRITICAL]
    assert report.categories["skills"].score is None


def test_missing_information_is_excluded_not_penalised() -> None:
    # A text with no experience, skills or education headings: rules needing those are n/a.
    text = "Jane Doe\njane@example.com +1 555 123 4567\n" + " ".join(["word"] * 400)
    report = score_document(doc_of(text))
    assert report.methodology["rules_evaluated"] < report.methodology["rules_total"]
    assert report.confidence < 100
    assert report.categories["keywords"].score is None  # general mode excludes keywords


def test_general_mode_has_no_job_rules_and_zero_keyword_weight() -> None:
    report = score_document(doc_of(STRONG))
    assert report.mode == MODE_GENERAL
    assert report.categories["keywords"].weight == 0
    assert all(not f.rule_code.startswith("keywords.") for f in report.findings)
    assert "keywords" not in report.methodology["eligible_categories"]


def test_job_mode_uses_all_eight_categories() -> None:
    report = score_document(doc_of(STRONG), job=job())
    assert report.mode == MODE_JOB
    assert report.methodology["weights"] == DEFAULT_WEIGHTS[MODE_JOB]


def test_disabled_rule_is_removed_from_scoring() -> None:
    config = ScoringConfig(disabled_rules=frozenset({"ats.special_characters"}))
    report = score_document(doc_of(STRONG), config=config)
    assert "ats.special_characters" in report.methodology["disabled_rules"]
    assert all(f.rule_code != "ats.special_characters" for f in report.findings)


def test_name_does_not_change_score() -> None:
    base = score_document(doc_of(STRONG))
    renamed = score_document(doc_of(STRONG.replace("Jane Doe", "Someone Else Entirely")))
    assert base.overall == renamed.overall


def test_methodology_states_limits_and_no_llm() -> None:
    methodology = score_document(doc_of(STRONG)).methodology
    assert methodology["llm_used"] is False
    assert methodology["rubric_version"] == "1.0.0"
    assert any("Spelling" in note for note in methodology["not_evaluated"])
    assert "estimates" in methodology["disclaimer"]


def test_findings_have_required_fields_and_ids() -> None:
    report = score_document(
        doc_of("EXPERIENCE\n- Helpful person\n- Thing happened here"), job=job()
    )
    ids = [f.issue_id for f in report.findings]
    assert ids == [f"ISS-{i:03d}" for i in range(1, len(ids) + 1)]
    for finding in report.issues:
        assert finding.category in CATEGORIES
        assert finding.severity in Severity.ALL
        assert finding.suggestion
        assert finding.confidence in {"high", "medium"}


def test_recommendations_group_issues_by_rule() -> None:
    report = score_document(
        doc_of("EXPERIENCE\n- Helpful person\n- Thing happened here"), job=job()
    )
    codes = [r["rule_code"] for r in report.recommendations]
    assert len(codes) == len(set(codes))
    priorities = [r["priority"] for r in report.recommendations]
    assert priorities == sorted(priorities)


def test_build_job_context_is_deterministic_and_skips_stopwords() -> None:
    context = build_job_context(
        title="Senior Python Developer",
        raw_text="We need Python and Django. The Python team uses PostgreSQL and Docker.",
        required_skills=["Python", "Python", ""],
        optional_skills=["Redis"],
    )
    assert context.terms[0] == "python"
    assert "the" not in context.terms
    assert context.required_skills == ("Python",)
    assert context.title_terms == ("senior", "python", "developer")


def test_scoring_config_from_settings_overrides(settings: object) -> None:
    settings.RESUME_SCORING = {"weights": {MODE_JOB: {"grammar": 10, "completeness": 0}}}  # type: ignore[attr-defined]
    config = ScoringConfig.from_settings()
    assert config.weights[MODE_JOB]["grammar"] == 10
    assert sum(config.weights[MODE_JOB].values()) == 100
