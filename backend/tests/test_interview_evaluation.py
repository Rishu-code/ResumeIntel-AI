"""Practice interview evaluation (EVALUATION_VERSION 2.0.0) and question plans (Phase 18)."""

from __future__ import annotations

import pytest

from apps.interviews.evaluation import (
    CONCEPTS,
    EVALUATION_VERSION,
    PROFILE_FOR_TYPE,
    PROFILES,
    evaluate_answer,
    follow_up_text,
    improved_outline,
)
from apps.interviews.plans import QUESTION_COUNT, build_conversation_plan

QUESTION = "Tell me about a time you improved a slow service."
STRONG = (
    "When our billing service was slow, I was responsible for finding the cause. "
    "I profiled the queries, added an index and rewrote the N+1 loop. As a result, p95 latency "
    "dropped by 40 percent and the team stopped getting paged for timeouts. We also added a "
    "regression test so the slowdown would be caught before release next time, which saved "
    "about two hours of on-call work each week for the whole group."
)
RAMBLE = (
    "um so basically you know it was kind of like a thing and um yeah i mean it was basically "
    "fine and you know we kind of did stuff and um it was sort of good i guess and basically "
    "that is it you know whatever um honestly fine"
)
JOB_TEXT = """About the role
We are hiring a backend engineer.

Requirements
- 3+ years of experience with Python and Django
- Strong PostgreSQL and Docker skills

Preferred
- Kubernetes or Celery experience

Responsibilities
- Build and maintain REST APIs
"""
RESUME = """Jane Example
Experience
Backend Engineer, Acme Ltd
- Built REST APIs in Django and PostgreSQL, cutting p95 latency by 40% in 2024
- Led a migration of billing jobs to Celery workers over six months
- Helped the team with code reviews and onboarding
Skills
Python, Django, PostgreSQL, Docker
Education
B.Sc. Computer Science
Projects
- Job tracker API built with Django REST framework and Docker compose for local runs
"""


# ---------- rubric profiles ----------


@pytest.mark.parametrize("name", list(PROFILES))
def test_every_profile_weights_sum_to_one(name: str) -> None:
    assert sum(PROFILES[name].values()) == pytest.approx(1.0)


def test_every_interview_type_maps_to_a_known_profile() -> None:
    assert set(PROFILE_FOR_TYPE.values()) <= set(PROFILES)
    assert {"hr", "behavioral", "technical", "project", "fresher", "role_specific"} <= set(
        PROFILE_FOR_TYPE
    )


def test_unknown_profile_is_refused() -> None:
    with pytest.raises(ValueError):
        evaluate_answer(QUESTION, STRONG, profile="made-up")


def test_strong_answer_scores_high_and_is_versioned() -> None:
    result = evaluate_answer(QUESTION, STRONG, profile="behavioral")
    assert result.score >= 8
    assert result.dimensions["completeness"] >= 0.75
    assert result.weights == pytest.approx(
        {"relevance": 0.25, "completeness": 0.5, "clarity": 0.25}, abs=0.001
    )
    assert result.breakdown()["evaluation_version"] == EVALUATION_VERSION == "2.0.0"


def test_filler_heavy_answer_scores_low_on_clarity() -> None:
    result = evaluate_answer(QUESTION, RAMBLE, profile="behavioral")
    assert result.dimensions["clarity"] <= 0.5
    assert result.score <= 4


def test_evaluation_is_consistent_for_the_same_text() -> None:
    first = evaluate_answer(QUESTION, STRONG, profile="technical", skill="postgresql")
    second = evaluate_answer(QUESTION, STRONG, profile="technical", skill="postgresql")
    assert first.breakdown() == second.breakdown()
    assert first.score == second.score


def test_technical_coverage_names_missing_concepts_without_judging_correctness() -> None:
    text = "I used a docker image and a container, and I did not need a volume here."
    result = evaluate_answer("How do you ship services?", text, profile="technical", skill="docker")
    check = result.concept_check
    assert check is not None
    assert set(check["mentioned"]) == {"image", "container", "volume"}
    assert check["not_mentioned"] == ["compose"]
    assert "does not verify" in check["note"]
    assert result.dimensions["technical_coverage"] == pytest.approx(0.75)


def test_technical_coverage_is_left_out_when_the_skill_has_no_concept_list() -> None:
    result = evaluate_answer(QUESTION, STRONG, profile="technical", skill="cobol")
    assert result.dimensions["technical_coverage"] is None
    assert "technical_coverage" not in result.weights
    assert sum(result.weights.values()) == pytest.approx(1.0)


def test_every_concept_list_has_at_least_three_concepts() -> None:
    assert all(len(values) >= 3 for values in CONCEPTS.values())


# ---------- follow-ups and outline ----------


def test_strong_answer_gets_no_follow_up() -> None:
    result = evaluate_answer(QUESTION, STRONG, profile="behavioral")
    assert (
        follow_up_text(
            question=QUESTION,
            dimensions=result.dimensions,
            concept_check=None,
            answer_text=STRONG,
            earlier_weak=[],
        )
        is None
    )


def test_weak_completeness_asks_for_the_action_and_the_result() -> None:
    # Relevant to the question, but with no situation, task or result details.
    answer = "I worked on the slow service and it improved."
    result = evaluate_answer(QUESTION, answer, profile="behavioral")
    assert result.dimensions["relevance"] == 1.0
    assert result.dimensions["completeness"] < 0.5
    text = follow_up_text(
        question=QUESTION,
        dimensions=result.dimensions,
        concept_check=None,
        answer_text=answer,
        earlier_weak=[],
    )
    assert text is not None and "specific action" in text and "measurable result" in text


def test_relevance_follow_up_names_only_topic_terms_not_question_words() -> None:
    text = follow_up_text(
        question=QUESTION,
        dimensions={"relevance": 0.0, "completeness": 1.0, "clarity": 1.0},
        concept_check=None,
        answer_text="I like cats.",
        earlier_weak=[],
    )
    assert text is not None
    assert "tell" not in text.split("did not address ")[1].split(".")[0]
    assert "improved" in text and "slow" in text


def test_missing_concept_drives_a_technical_follow_up() -> None:
    answer = "I used a docker image."
    result = evaluate_answer("How do you ship?", answer, profile="technical", skill="docker")
    text = follow_up_text(
        question="How do you ship?",
        dimensions={
            "relevance": 1.0,
            "technical_coverage": 0.25,
            "completeness": 1.0,
            "clarity": 1.0,
        },
        concept_check=result.concept_check,
        answer_text=answer,
        earlier_weak=[],
    )
    # The first concept the answer did not name is "container".
    assert result.concept_check["not_mentioned"][0] == "container"
    assert text is not None and "container" in text and "docker" in text


def test_repeated_weakness_is_named_in_the_follow_up() -> None:
    text = follow_up_text(
        question=QUESTION,
        dimensions={"completeness": 0.1, "relevance": 1.0, "clarity": 1.0},
        concept_check=None,
        answer_text="x",
        earlier_weak=["completeness"],
    )
    assert text is not None and "also been a gap in your earlier answers" in text


def test_outline_uses_the_users_own_sentence_and_leaves_placeholders() -> None:
    outline = improved_outline(QUESTION, STRONG, {"completeness": 0.2})
    assert any("[the steps you personally took]" in step for step in outline)
    assert any("Result: [" in step for step in outline)
    longest = max((s.strip() for s in STRONG.split(".") if s.strip()), key=len)
    assert any(longest[:60] in step for step in outline)


def test_outline_skips_the_result_placeholder_when_completeness_is_strong() -> None:
    outline = improved_outline(QUESTION, STRONG, {"completeness": 0.9})
    assert not any(step.startswith("Result:") for step in outline)


# ---------- question plans ----------


@pytest.mark.parametrize("interview_type", list(PROFILE_FOR_TYPE))
@pytest.mark.parametrize("difficulty", list(QUESTION_COUNT))
def test_plan_length_matches_difficulty_and_has_no_duplicates(
    interview_type: str, difficulty: str
) -> None:
    plan = build_conversation_plan(
        interview_type=interview_type,
        difficulty=difficulty,
        role_title="Backend engineer",
        job_title="Backend engineer",
        job_raw_text=JOB_TEXT,
        resume_text=RESUME,
    )
    assert len(plan) == QUESTION_COUNT[difficulty]
    assert len({item.text for item in plan}) == len(plan)


def test_fresher_plan_never_asks_about_years_of_experience() -> None:
    plan = build_conversation_plan(
        interview_type="fresher",
        difficulty="hard",
        role_title="Backend engineer",
        job_title="Backend engineer",
        job_raw_text=JOB_TEXT,
        resume_text=RESUME,
    )
    assert not any(item.category == "experience" for item in plan)
    assert any(item.category == "project" for item in plan)


def test_technical_plan_tags_skill_questions_with_the_job_skill() -> None:
    plan = build_conversation_plan(
        interview_type="technical",
        difficulty="medium",
        role_title="Backend engineer",
        job_title="Backend engineer",
        job_raw_text=JOB_TEXT,
        resume_text=RESUME,
    )
    skills = [item.skill for item in plan if item.category == "skill"]
    assert "python" in skills and "postgresql" in skills
    assert any("trade-offs" in item.text for item in plan)


def test_project_plan_quotes_the_resume_project_from_the_twin() -> None:
    plan = build_conversation_plan(
        interview_type="project",
        difficulty="medium",
        role_title="Backend engineer",
        resume_text=RESUME,
    )
    assert any("Job tracker API" in item.text for item in plan)


def test_role_specific_plan_uses_job_responsibilities() -> None:
    plan = build_conversation_plan(
        interview_type="role_specific",
        difficulty="medium",
        role_title="Backend engineer",
        job_title="Backend engineer",
        job_raw_text=JOB_TEXT,
        resume_text=RESUME,
    )
    assert any(item.category == "responsibility" and "REST APIs" in item.text for item in plan)


def test_plan_without_sources_falls_back_to_the_fixed_banks() -> None:
    plan = build_conversation_plan(
        interview_type="technical", difficulty="easy", role_title="Analyst"
    )
    assert len(plan) == QUESTION_COUNT["easy"]
    assert all(item.text for item in plan)
