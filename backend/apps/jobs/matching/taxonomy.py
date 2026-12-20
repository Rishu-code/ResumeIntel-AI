"""Skill taxonomy: canonical names, aliases and groups for transferable skills.

This is a fixed, reviewable list. Adding a skill means adding a line here. Aliases are matched on
word boundaries, so short words that are common English ('go', 'rest', 'cv') are not aliases.
"""

from __future__ import annotations

import re

# canonical name -> aliases (lowercase)
SKILL_ALIASES: dict[str, tuple[str, ...]] = {
    "python": ("python3", "py"),
    "javascript": ("js", "ecmascript"),
    "typescript": ("ts",),
    "java": (),
    "c++": ("cpp",),
    "c#": ("csharp", "c sharp"),
    "go": ("golang",),
    "rust": (),
    "sql": (),
    "react": ("reactjs", "react.js"),
    "next.js": ("nextjs", "next js"),
    "node.js": ("node", "nodejs", "node js"),
    "django": (),
    "django rest framework": ("drf", "django-rest-framework"),
    "flask": (),
    "fastapi": ("fast api",),
    "rest api": ("rest apis", "restful", "restful api", "restful apis"),
    "graphql": (),
    "postgresql": ("postgres", "psql"),
    "mysql": (),
    "sqlite": (),
    "mongodb": ("mongo",),
    "redis": (),
    "celery": (),
    "docker": (),
    "kubernetes": ("k8s",),
    "aws": ("amazon web services",),
    "azure": ("microsoft azure",),
    "gcp": ("google cloud", "google cloud platform"),
    "linux": (),
    "git": (),
    "ci/cd": ("cicd", "ci cd", "continuous integration"),
    "terraform": (),
    "pytest": (),
    "selenium": (),
    "pandas": (),
    "numpy": (),
    "scikit-learn": ("sklearn", "scikit learn"),
    "pytorch": ("torch",),
    "tensorflow": ("tf",),
    "keras": (),
    "machine learning": ("ml",),
    "deep learning": ("dl",),
    "natural language processing": ("nlp",),
    "computer vision": (),
    "large language models": ("llm", "llms", "large language model"),
    "retrieval augmented generation": ("rag",),
    "langchain": (),
    "hugging face": ("huggingface", "transformers"),
    "spacy": (),
    "spark": ("apache spark", "pyspark"),
    "airflow": ("apache airflow",),
    "tableau": (),
    "power bi": ("powerbi",),
    "excel": ("microsoft excel",),
    "statistics": (),
    "data analysis": ("data analytics",),
    "react native": (),
    "vue": ("vue.js", "vuejs"),
    "angular": (),
    "html": (),
    "css": (),
    "tailwind css": ("tailwind",),
}

# Skills in the same group count as transferable evidence for one another.
TRANSFERABLE_GROUPS: tuple[frozenset[str], ...] = (
    frozenset({"django", "flask", "fastapi", "django rest framework"}),
    frozenset({"postgresql", "mysql", "sqlite"}),
    frozenset({"mongodb", "redis"}),
    frozenset({"aws", "azure", "gcp"}),
    frozenset({"pytorch", "tensorflow", "keras"}),
    frozenset({"react", "vue", "angular", "next.js"}),
    frozenset({"docker", "kubernetes"}),
    frozenset(
        {"machine learning", "deep learning", "natural language processing", "computer vision"}
    ),
    frozenset({"tableau", "power bi"}),
    frozenset({"spark", "airflow"}),
)

DEGREE_LEVELS: dict[str, int] = {"diploma": 1, "bachelor": 2, "master": 3, "phd": 4}
DEGREE_PATTERNS: dict[str, re.Pattern[str]] = {
    "phd": re.compile(r"\b(ph\.?\s?d|doctorate|doctoral)\b", re.IGNORECASE),
    "master": re.compile(r"\b(master'?s?|m\.?\s?sc|m\.?\s?s|m\.?\s?tech|mba)\b", re.IGNORECASE),
    "bachelor": re.compile(
        r"\b(bachelor'?s?|b\.?\s?sc|b\.?\s?s|b\.?\s?tech|b\.?\s?e|b\.?\s?a)\b", re.IGNORECASE
    ),
    "diploma": re.compile(r"\b(diploma|associate degree)\b", re.IGNORECASE),
}

# Certifications recognised in job descriptions. Only these names are extracted.
KNOWN_CERTIFICATIONS: tuple[str, ...] = (
    "aws certified solutions architect",
    "aws certified developer",
    "aws certified",
    "azure fundamentals",
    "google cloud certified",
    "pmp",
    "cissp",
    "ccna",
    "comptia security+",
    "scrum master",
)


def _alias_pattern(term: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![\w+#.]){re.escape(term)}(?![\w+#])", re.IGNORECASE)


_PATTERNS: dict[str, tuple[re.Pattern[str], ...]] = {
    canonical: tuple(_alias_pattern(t) for t in (canonical, *aliases))
    for canonical, aliases in SKILL_ALIASES.items()
}


def find_skills(text: str) -> list[str]:
    """Canonical skills mentioned in the text, in taxonomy order, each once."""
    return [c for c, patterns in _PATTERNS.items() if any(p.search(text) for p in patterns)]


def normalise_skill(name: str) -> str | None:
    """Map a free-text skill name to its canonical form, or None if it is not in the taxonomy."""
    cleaned = name.strip().lower()
    for canonical, aliases in SKILL_ALIASES.items():
        if cleaned == canonical or cleaned in aliases:
            return canonical
    return None


def related_skills(skill: str) -> frozenset[str]:
    for group in TRANSFERABLE_GROUPS:
        if skill in group:
            return group - {skill}
    return frozenset()
