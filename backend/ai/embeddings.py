"""Embedding model factory (Sentence Transformers, runs locally, no external API call)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from django.core.exceptions import ImproperlyConfigured

from ai.config import get_ai_config


@lru_cache(maxsize=1)
def get_embedding_model() -> Any:
    """Load the sentence-transformers model once per process.

    The first call downloads model weights, so workers should warm this up at start-up
    rather than inside a user request.
    """
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:  # pragma: no cover - depends on optional install
        raise ImproperlyConfigured(
            "Install the AI extra (uv sync --extra ai) to compute embeddings."
        ) from exc

    return SentenceTransformer(get_ai_config().embedding_model)
