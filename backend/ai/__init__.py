"""AI services: LLM providers, embeddings and LangGraph pipelines.

Heavy dependencies (LangChain Gemini, sentence-transformers, torch) are imported lazily inside
the factory functions, so the API and workers start even when the `ai` extra is not installed.
"""
