"""Ingest and retrieval. Retrieval is keyword overlap over approved chunks; no model is used."""

from __future__ import annotations

import re
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.knowledge.models import KnowledgeChunk, KnowledgeSource

TOKEN = re.compile(r"[a-z][a-z0-9+#.]+")
STOP = frozenset({"the", "and", "for", "with", "that", "this", "from", "your", "are", "not"})


class IngestError(ValueError):
    pass


def _terms(text: str) -> set[str]:
    return {t for t in TOKEN.findall(text.lower()) if t not in STOP and len(t) > 2}


@transaction.atomic
def ingest_source(
    *,
    slug: str,
    title: str,
    licence: str,
    chunks: list[str],
    publisher: str = "",
    url: str = "",
) -> KnowledgeSource:
    """Create a draft source. Refuses a missing licence; an approval step is still required."""
    if not licence.strip():
        raise IngestError("A licence must be recorded before a source is ingested.")
    if not chunks or any(not c.strip() for c in chunks):
        raise IngestError("Each source needs at least one non-empty chunk.")
    source = KnowledgeSource.objects.create(
        slug=slug, title=title, licence=licence.strip(), publisher=publisher, url=url
    )
    KnowledgeChunk.objects.bulk_create(
        KnowledgeChunk(source=source, position=i, text=text.strip())
        for i, text in enumerate(chunks, start=1)
    )
    return source


def approve_source(source: KnowledgeSource) -> KnowledgeSource:
    if not source.licence.strip():
        raise IngestError("Cannot approve a source without a recorded licence.")
    source.status = KnowledgeSource.Status.APPROVED
    source.approved_at = timezone.now()
    source.save(update_fields=["status", "approved_at", "updated_at"])
    return source


def retrieve(query: str, limit: int = 3) -> list[dict[str, Any]]:
    """Approved chunks sharing the most query terms, each with its citation ID."""
    wanted = _terms(query)
    if not wanted:
        return []
    chunks = KnowledgeChunk.objects.select_related("source").filter(
        source__status=KnowledgeSource.Status.APPROVED
    )
    scored: list[tuple[int, int, dict[str, Any]]] = []
    for chunk in chunks:
        overlap = len(wanted & _terms(chunk.text))
        if overlap:
            scored.append(
                (
                    -overlap,
                    len(chunk.text),
                    {
                        "source_id": chunk.source.slug,
                        "chunk_id": str(chunk.pk),
                        "text": chunk.text,
                        "licence": chunk.source.licence,
                        "url": chunk.source.url,
                        "matched_terms": sorted(wanted & _terms(chunk.text)),
                    },
                )
            )
    scored.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in scored[:limit]]
