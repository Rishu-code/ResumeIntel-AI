"""Digital twin (FR-901) and evidence checker (FR-902) endpoints. Both read the latest version."""

from __future__ import annotations

from typing import Any

from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import APIException
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analysis.evidence import ELEMENT_QUERIES, ELEMENTS, evaluate_bullet, suggestion_for
from apps.analysis.scoring.document import build_document
from apps.analysis.services import score_resume_version
from apps.analysis.twin import build_twin, validate_twin
from apps.knowledge.services import retrieve
from apps.resumes.models import Resume


class TwinApiError(APIException):
    def __init__(self, code: str, status_code: int, message: str) -> None:
        self.error_code = code
        self.status_code = status_code
        self.default_detail = message
        super().__init__(detail=message, code=code)


class _LatestVersionView(APIView):
    permission_classes = [IsAuthenticated]

    def _version(self, request: Request, pk: str) -> Any:
        resume = get_object_or_404(Resume.objects.filter(owner=request.user), pk=pk)
        version = resume.versions.order_by("-version_number").first()
        if version is None:
            raise TwinApiError("no_version", 409, "This resume has no text version to read.")
        return version


class ResumeTwinView(_LatestVersionView):
    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request, pk: str) -> Response:
        """The structured twin of the latest version, with its deterministic score."""
        version = self._version(request, pk)
        sections = list(version.sections.values("kind", "heading", "position", "body"))
        twin = build_twin(version.content_text or "", sections)
        validate_twin(twin)
        report = score_resume_version(version)
        return Response(
            {
                "twin": twin,
                "version_id": str(version.pk),
                "score": {"overall": report.overall, "confidence": report.confidence},
                "disclaimer": (
                    "The score is an estimate produced by ResumeIntel AI from fixed rules. "
                    "It is not an actual employer ATS result."
                ),
            }
        )


class ResumeEvidenceView(_LatestVersionView):
    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request, pk: str) -> Response:
        """Claims in experience, projects and achievements, with each missing element named."""
        version = self._version(request, pk)
        sections = list(version.sections.values("kind", "heading", "position", "body"))
        doc = build_document(version.content_text or "", sections)
        knowledge_cache: dict[str, list[dict[str, Any]]] = {}
        claims: list[dict[str, Any]] = []
        for bullet in doc.bullets(("experience", "projects", "achievements")):
            evaluation = evaluate_bullet(bullet.text)
            flags = []
            for element in evaluation.missing:
                if element not in knowledge_cache:
                    knowledge_cache[element] = retrieve(ELEMENT_QUERIES[element], 2)
                flags.append(
                    {
                        "element": element,
                        "suggestion": suggestion_for(element),
                        "knowledge": [
                            {"source_id": k["source_id"], "chunk_id": k["chunk_id"]}
                            for k in knowledge_cache[element]
                        ],
                    }
                )
            claims.append(
                {
                    "section": bullet.kind,
                    "text": bullet.text,
                    "elements_present": list(evaluation.present),
                    "elements_missing": list(evaluation.missing),
                    "flags": flags,
                }
            )
        flagged = [c for c in claims if c["elements_missing"]]
        return Response(
            {
                "elements": list(ELEMENTS),
                "claims": claims,
                "summary": {
                    "checked": len(claims),
                    "flagged": len(flagged),
                    "complete": len(claims) - len(flagged),
                },
                "methodology": {
                    "rules": "fixed, explainable rules; no model is used",
                    "evaluation": "tests/test_evidence_checker.py, labelled set of 40 bullets",
                },
            }
        )
