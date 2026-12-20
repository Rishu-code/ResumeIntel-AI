"""PDF report generation with ReportLab. Built only from stored analysis rows; no LLM text is used.

`report_sections` returns the structured content (testable without rendering). `render_pdf` turns
it into bytes. The report states that scores are estimates and not employer ATS results.
"""

from __future__ import annotations

import io
from typing import Any
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.analysis.models import ResumeAnalysis, ResumeIssue, ResumeRecommendation
from apps.analysis.scoring.model import CATEGORIES, DISCLAIMER, Severity
from apps.resumes.models import ResumeSection

SECTION_TITLES = (
    "Resume overview",
    "Overall score",
    "ATS compatibility",
    "Category scores",
    "Skills analysis",
    "Detected issues",
    "Recommendations",
    "Improvement priorities",
    "Scoring methodology",
    "Disclaimer",
)
MAX_ISSUES_IN_REPORT = 60
CATEGORY_LABELS = {
    "ats_compatibility": "ATS compatibility",
    "skills": "Skills",
    "experience": "Experience",
    "keywords": "Keywords",
    "achievements": "Achievements",
    "formatting": "Formatting",
    "grammar": "Grammar",
    "completeness": "Completeness",
}


def _issue_row(issue: ResumeIssue) -> dict[str, Any]:
    return {
        "issue_id": issue.issue_id,
        "severity": issue.severity,
        "category": CATEGORY_LABELS.get(issue.category, issue.category),
        "message": issue.message,
        "suggestion": issue.suggestion,
        "source_text": issue.source_text,
        "score_impact": float(issue.score_impact),
        "confidence": issue.confidence,
    }


def report_sections(analysis: ResumeAnalysis) -> dict[str, Any]:
    score = analysis.score
    version = analysis.resume_version
    issues = list(analysis.issues.exclude(severity=Severity.PASSED).order_by("issue_id"))
    passed = list(analysis.issues.filter(severity=Severity.PASSED).order_by("issue_id"))
    recommendations = list(
        ResumeRecommendation.objects.filter(analysis=analysis).order_by("priority", "-created_at")
    )
    skills_body = ResumeSection.objects.filter(version=version, kind="skills").values_list(
        "body", flat=True
    )
    skills = [
        s.strip() for body in skills_body for s in body.replace("\n", ",").split(",") if s.strip()
    ]
    skill_gaps = [
        i for i in issues if i.rule_code.startswith("skills.") and "not found" in i.message
    ]
    priority = sorted(issues, key=lambda i: (Severity.RANK[i.severity], -float(i.score_impact)))[
        :10
    ]
    categories = [
        {
            "label": CATEGORY_LABELS.get(name, name),
            "score": data.get("score"),
            "weight": data.get("weight"),
        }
        for name, data in score.category_scores.items()
    ]
    methodology = score.methodology
    return {
        "title": "ResumeIntel AI resume analysis report",
        "resume_title": version.resume.title,
        "generated_at": timezone.now().strftime("%Y-%m-%d %H:%M UTC"),
        "analysis_id": str(analysis.pk),
        "mode": "Job-targeted" if analysis.target_job_id else "General",
        "target_job": analysis.target_job.title if analysis.target_job_id else None,
        "overall": score.overall,
        "confidence": score.confidence,
        "categories": categories,
        "ats_score": score.category_scores.get("ats_compatibility", {}).get("score"),
        "skills": skills[:60],
        "skill_gaps": [_issue_row(i) for i in skill_gaps],
        "issues": [_issue_row(i) for i in issues[:MAX_ISSUES_IN_REPORT]],
        "issues_total": len(issues),
        "passed": [
            {"message": p.message, "category": CATEGORY_LABELS.get(p.category, p.category)}
            for p in passed
        ],
        "recommendations": [
            {"priority": r.priority, "title": r.title, "body": r.body} for r in recommendations
        ],
        "priorities": [_issue_row(i) for i in priority],
        "methodology": {
            "rubric_version": score.formula_version,
            "weights": methodology.get("weights", {}),
            "confidence_formula": methodology.get("confidence_formula", ""),
            "overall_formula": methodology.get("overall_formula", ""),
            "not_evaluated": methodology.get("not_evaluated", []),
            "llm_used": methodology.get("llm_used", False),
        },
        "disclaimer": DISCLAIMER,
        "section_titles": SECTION_TITLES,
        "category_order": list(CATEGORIES),
    }


def _table(rows: list[list[str]], widths: list[float]) -> Table:
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#9ca3af")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def render_pdf(data: dict[str, Any]) -> bytes:
    styles = getSampleStyleSheet()
    body = styles["BodyText"]
    head = styles["Heading2"]

    def p(text: object) -> Paragraph:
        return Paragraph(escape(str(text)), body)

    story: list[Any] = []

    # 1. Cover page
    story += [
        Spacer(1, 40 * mm),
        Paragraph(escape(data["title"]), styles["Title"]),
        Spacer(1, 8 * mm),
    ]
    story += [p(f"Resume: {data['resume_title']}"), p(f"Generated: {data['generated_at']}")]
    story += [p(f"Analysis: {data['analysis_id']}"), p(f"Mode: {data['mode']}")]
    if data["target_job"]:
        story.append(p(f"Target job: {data['target_job']}"))
    story += [Spacer(1, 10 * mm), p(DISCLAIMER), PageBreak()]

    # 2. Resume overview
    story.append(Paragraph(escape(SECTION_TITLES[0]), head))
    story.append(p(f"Open issues found: {data['issues_total']}."))
    story.append(
        p(
            "Included in this report: the first "
            f"{min(len(data['issues']), MAX_ISSUES_IN_REPORT)} issues."
        )
    )

    # 3. Overall score
    story += [
        Paragraph(escape(SECTION_TITLES[1]), head),
        p(f"Overall score: {data['overall']} / 100"),
    ]
    story.append(
        p(
            f"Score confidence: {data['confidence']} / 100 "
            "(share of rubric points that could be evaluated)."
        )
    )

    # 4. ATS compatibility
    story += [Paragraph(escape(SECTION_TITLES[2]), head)]
    ats = data["ats_score"]
    story.append(
        p(
            "Not evaluated (no text)."
            if ats is None
            else f"ATS compatibility estimate: {ats} / 100."
        )
    )
    story.append(p("This is an estimate by ResumeIntel AI, not an employer ATS result."))

    # 5. Category scores
    story += [Paragraph(escape(SECTION_TITLES[3]), head)]
    rows = [["Category", "Score", "Weight"]]
    for c in data["categories"]:
        rows.append(
            [c["label"], "n/a" if c["score"] is None else f"{c['score']}", f"{c['weight']}%"]
        )
    story += [_table(rows, [90 * mm, 30 * mm, 30 * mm]), Spacer(1, 4 * mm)]

    # 6. Skills analysis
    story += [Paragraph(escape(SECTION_TITLES[4]), head)]
    story.append(
        p("Skills found: " + (", ".join(data["skills"]) if data["skills"] else "none listed"))
    )
    if data["skill_gaps"]:
        story.append(
            p(
                "Missing required skills: "
                + "; ".join(g["source_text"] or g["message"] for g in data["skill_gaps"])
            )
        )

    # 7. Detected issues
    story += [Paragraph(escape(SECTION_TITLES[5]), head)]
    if not data["issues"]:
        story.append(p("No open issues were detected."))
    else:
        rows = [["ID", "Severity", "Category", "Issue", "Impact"]]
        for i in data["issues"]:
            rows.append(
                [
                    i["issue_id"],
                    i["severity"],
                    i["category"],
                    Paragraph(escape(i["message"]), styles["BodyText"]),
                    f"{i['score_impact']:.2f}",
                ]
            )
        story.append(_table(rows, [18 * mm, 20 * mm, 30 * mm, 90 * mm, 18 * mm]))

    # 8. Recommendations
    story += [Paragraph(escape(SECTION_TITLES[6]), head)]
    for r in data["recommendations"]:
        story.append(p(f"[P{r['priority']}] {r['title']}: {r['body']}"))

    # 9. Improvement priorities
    story += [Paragraph(escape(SECTION_TITLES[7]), head)]
    for i, item in enumerate(data["priorities"], start=1):
        story.append(
            p(
                f"{i}. {item['message']} ({item['severity']}, "
                f"estimated impact {item['score_impact']:.2f} points)"
            )
        )
    if not data["priorities"]:
        story.append(p("Nothing to prioritise."))

    # 10. Methodology
    story += [Paragraph(escape(SECTION_TITLES[8]), head)]
    m = data["methodology"]
    story.append(
        p(
            f"Rubric version {m['rubric_version']}. Deterministic rules; "
            f"LLM used: {'yes' if m['llm_used'] else 'no'}."
        )
    )
    story.append(p(f"Overall: {m['overall_formula']}."))
    story.append(p(f"Confidence: {m['confidence_formula']}."))
    for note in m["not_evaluated"]:
        story.append(p(f"Not evaluated: {note}"))

    # 11. Disclaimer
    story += [Paragraph(escape(SECTION_TITLES[9]), head), p(DISCLAIMER)]

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=data["title"],
        author="ResumeIntel AI",
    )
    doc.build(story)
    return buffer.getvalue()
