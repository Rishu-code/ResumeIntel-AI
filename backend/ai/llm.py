"""Chat model factory. Gemini is the only provider in the MVP."""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ImproperlyConfigured

from ai.config import get_ai_config


def build_chat_model(**overrides: Any) -> Any:
    """Return a LangChain chat model backed by Gemini.

    Imports langchain-google-genai lazily so the rest of the backend does not need the `ai` extra.
    Raises ImproperlyConfigured when the API key is missing, never silently falling back.
    """
    config = get_ai_config()
    if not config.gemini_configured or config.gemini_api_key is None:
        raise ImproperlyConfigured("GEMINI_API_KEY is required to create a Gemini chat model.")

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
    except ImportError as exc:  # pragma: no cover - depends on optional install
        raise ImproperlyConfigured(
            "Install the AI extra (uv sync --extra ai) to use Gemini models."
        ) from exc

    return ChatGoogleGenerativeAI(
        model=config.gemini_model,
        google_api_key=config.gemini_api_key.get_secret_value(),
        **overrides,
    )
