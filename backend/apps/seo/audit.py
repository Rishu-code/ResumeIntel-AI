"""SEO audit for pages and posts. Errors block release (non-zero exit in `audit_seo`);
warnings are advice. Rules are fixed and deterministic."""

from __future__ import annotations

from dataclasses import dataclass

from apps.blog.models import BlogPost
from apps.seo.models import RolePage, SEOPage

TITLE_MIN = 10
DESCRIPTION_MIN = 50


@dataclass(frozen=True)
class Issue:
    level: str  # "error" or "warning"
    target: str
    code: str
    message: str


def audit() -> list[Issue]:
    issues: list[Issue] = []
    titles: dict[str, list[str]] = {}

    def note_title(target: str, title: str) -> None:
        titles.setdefault(title.strip().lower(), []).append(target)

    for page in SEOPage.objects.all():
        note_title(page.path, page.title)
        if len(page.title.strip()) < TITLE_MIN:
            issues.append(Issue("warning", page.path, "short_title", "Title is very short."))
        if not page.meta_description.strip():
            issues.append(Issue("warning", page.path, "missing_meta", "No meta description."))
        elif len(page.meta_description) < DESCRIPTION_MIN:
            issues.append(
                Issue("warning", page.path, "short_meta", "Meta description is very short.")
            )

    for role in RolePage.objects.filter(status=RolePage.Status.PUBLISHED):
        note_title(role.path, role.title)
        if not role.meta_description.strip():
            issues.append(Issue("error", role.path, "missing_meta", "No meta description."))
        if not role.h1.strip():
            issues.append(Issue("error", role.path, "missing_h1", "No H1."))
        if len(role.faq) < 2:
            issues.append(Issue("error", role.path, "faq_too_short", "Needs at least 2 FAQs."))

    for post in BlogPost.objects.filter(status=BlogPost.Status.PUBLISHED):
        target = f"/blog/{post.slug}"
        note_title(target, post.title)
        if not post.excerpt.strip():
            issues.append(Issue("warning", target, "missing_excerpt", "No excerpt."))

    for targets in titles.values():
        if len(targets) > 1:
            for target in targets:
                issues.append(
                    Issue("error", target, "duplicate_title", "Title is used on another page.")
                )
    return issues
