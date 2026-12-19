"""Optional spaCy model. Without it, extraction uses patterns only and lowers confidence."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def load_nlp() -> Any | None:
    if not settings.RESUME_NLP_ENABLED:
        return None
    try:
        import spacy
    except ImportError:
        return None
    try:
        return spacy.load(settings.SPACY_MODEL)
    except OSError:
        logger.warning(
            "spaCy model %s is not installed; using pattern rules only", settings.SPACY_MODEL
        )
        return None


def model_label(nlp: Any | None) -> str | None:
    if nlp is None:
        return None
    meta = nlp.meta
    return f"{meta.get('name', 'spacy')}-{meta.get('version', '')}".rstrip("-")
