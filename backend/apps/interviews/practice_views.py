"""Endpoints for practice interviews and recruiter simulations.

Practice interview:
  POST   /api/v1/interviews/start/
  GET    /api/v1/interviews/history/
  GET    /api/v1/interviews/{id}/           state, for recovery after a reload
  POST   /api/v1/interviews/{id}/answer/
  POST   /api/v1/interviews/{id}/complete/
  GET    /api/v1/interviews/{id}/feedback/
  DELETE /api/v1/interviews/{id}/transcript/

Recruiter simulation: /api/v1/recruiter-simulations/ (create, list, retrieve, delete).
"""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.interviews.conversation import (
    answer_question,
    complete_interview,
    delete_transcript,
    feedback_report,
    history,
    interview_state,
    start_interview,
)
from apps.interviews.models import InterviewSession, RecruiterSimulation
from apps.interviews.practice_serializers import (
    AnswerSerializer,
    RecruiterSimulationSerializer,
    StartInterviewSerializer,
)
from apps.interviews.recruiter_services import run_simulation
from apps.interviews.serializers import InterviewFeedbackSerializer
from core.viewsets import OwnedModelViewSet


def _session_for(request: Request, pk: Any) -> InterviewSession:
    return get_object_or_404(InterviewSession, pk=pk, owner=request.user)


class InterviewStartView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=StartInterviewSerializer, responses={201: None})
    def post(self, request: Request) -> Response:
        serializer = StartInterviewSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        session = start_interview(
            owner=request.user,
            role_title=data["role_title"],
            interview_type=data["interview_type"],
            difficulty=data["difficulty"],
            job=data.get("job"),
            resume_version=data.get("resume_version"),
            voice=data["voice"],
            voice_consent=data["voice_consent"],
        )
        return Response(interview_state(session), status=status.HTTP_201_CREATED)


class InterviewHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: None})
    def get(self, request: Request) -> Response:
        return Response(history(request.user))


class InterviewStateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: None})
    def get(self, request: Request, pk: str) -> Response:
        return Response(interview_state(_session_for(request, pk)))


class InterviewAnswerView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=AnswerSerializer, responses={201: InterviewFeedbackSerializer})
    def post(self, request: Request, pk: str) -> Response:
        session = _session_for(request, pk)
        serializer = AnswerSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result = answer_question(
            session_id=session.pk,
            owner=request.user,
            question=data["question"],
            text=data["text"],
            elapsed_seconds=data.get("elapsed_seconds"),
            input_mode=data["input_mode"],
        )
        session.refresh_from_db()
        return Response(
            {
                "answer_id": result["answer_id"],
                "feedback": InterviewFeedbackSerializer(result["feedback"]).data,
                "follow_up_added": result["follow_up_added"],
                "all_answered": result["all_answered"],
                "state": interview_state(session),
            },
            status=status.HTTP_201_CREATED,
        )


class InterviewCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={200: None})
    def post(self, request: Request, pk: str) -> Response:
        session = complete_interview(_session_for(request, pk), actor=request.user)
        return Response(interview_state(session))


class InterviewFeedbackView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: None})
    def get(self, request: Request, pk: str) -> Response:
        return Response(feedback_report(_session_for(request, pk)))


class InterviewTranscriptView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={200: None})
    def delete(self, request: Request, pk: str) -> Response:
        session = delete_transcript(_session_for(request, pk), actor=request.user)
        return Response(interview_state(session))


class RecruiterSimulationViewSet(OwnedModelViewSet):
    serializer_class = RecruiterSimulationSerializer
    filterset_fields = ["mode"]
    ordering_fields = ["created_at"]
    http_method_names = ["get", "post", "delete", "head", "options"]

    def get_queryset(self) -> QuerySet[RecruiterSimulation]:
        base = RecruiterSimulation.objects.select_related("resume_version", "job")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

    def perform_create(self, serializer: Any) -> None:
        data = serializer.validated_data
        serializer.instance = run_simulation(
            owner=self.request.user,
            resume_version=data["resume_version"],
            mode=data["mode"],
            job=data.get("job"),
        )
