"""Job-description term extraction. Deterministic: frequency-ranked tokens with a fixed

stopword list."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from apps.analysis.scoring.lexicons import STOPWORDS, TOKEN
from apps.analysis.scoring.model import JobContext

MAX_TERMS = 25


def build_job_context(
    *,
    title: str,
    raw_text: str,
    required_skills: Iterable[str],
    optional_skills: Iterable[str],
) -> JobContext:
    tokens = [t for t in TOKEN.findall(raw_text.lower()) if len(t) >= 3 and t not in STOPWORDS]
    counts = Counter(tokens)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    title_terms = tuple(
        dict.fromkeys(t for t in TOKEN.findall(title.lower()) if len(t) >= 3 and t not in STOPWORDS)
    )
    return JobContext(
        title=title,
        terms=tuple(term for term, _ in ranked[:MAX_TERMS]),
        required_skills=tuple(dict.fromkeys(s for s in required_skills if s)),
        optional_skills=tuple(dict.fromkeys(s for s in optional_skills if s)),
        title_terms=title_terms,
    )
