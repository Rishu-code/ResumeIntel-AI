from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apps.interviews.models import (
    InterviewAnswer,
    InterviewFeedback,
    InterviewQuestion,
    InterviewSession,
)
from apps.interviews.serializers import (
    GenerateQuestionsSerializer,
    InterviewAnswerSerializer,
    InterviewFeedbackSerializer,
    InterviewQuestionSerializer,
    InterviewSessionSerializer,
)
from apps.interviews.services import (
    complete_session,
    generate_questions,
    session_summary,
    start_session,
    submit_answer,
)
from core.viewsets import OwnedCreateListViewSet, OwnedModelViewSet, OwnedReadOnlyViewSet


class InterviewSessionViewSet(OwnedModelViewSet):
    serializer_class = InterviewSessionSerializer
    filterset_fields = ["status", "difficulty", "job"]
    search_fields = ["role_title"]
    ordering_fields = ["created_at", "started_at"]

    def get_queryset(self) -> QuerySet[InterviewSession]:
        base = InterviewSession.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

    @extend_schema(request=None, responses={200: InterviewSessionSerializer})
    @action(detail=True, methods=["post"])
    def start(self, request: Request, pk: str | None = None) -> Response:
        session = start_session(self.get_object(), actor=request.user)
        return Response(InterviewSessionSerializer(session).data)

    @extend_schema(request=None, responses={200: InterviewSessionSerializer})
    @action(detail=True, methods=["post"])
    def complete(self, request: Request, pk: str | None = None) -> Response:
        session = complete_session(self.get_object(), actor=request.user)
        return Response(InterviewSessionSerializer(session).data)

    @extend_schema(
        request=GenerateQuestionsSerializer,
        responses={201: InterviewQuestionSerializer(many=True)},
    )
    @action(detail=True, methods=["post"], url_path="generate-questions")
    def generate_questions(self, request: Request, pk: str | None = None) -> Response:
        serializer = GenerateQuestionsSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        questions = generate_questions(
            self.get_object(),
            actor=request.user,
            count=serializer.validated_data["count"],
            resume_version=serializer.validated_data.get("resume_version"),
        )
        return Response(InterviewQuestionSerializer(questions, many=True).data, status=201)

    @extend_schema(request=None, responses={200: None})
    @action(detail=True, methods=["get"])
    def summary(self, request: Request, pk: str | None = None) -> Response:
        return Response(session_summary(self.get_object()))


class InterviewQuestionViewSet(OwnedModelViewSet):
    serializer_class = InterviewQuestionSerializer
    owner_lookup = "session__owner"
    filterset_fields = ["session", "category"]
    ordering = ["position"]
    ordering_fields = ["position"]

    def get_queryset(self) -> QuerySet[InterviewQuestion]:
        base = InterviewQuestion.objects.select_related("session")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(session__owner=user)


class InterviewAnswerViewSet(OwnedCreateListViewSet):
    serializer_class = InterviewAnswerSerializer
    filterset_fields = ["question"]
    ordering_fields = ["created_at"]

    def get_queryset(self) -> QuerySet[InterviewAnswer]:
        base = InterviewAnswer.objects.select_related("question")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

    def perform_create(self, serializer: Any) -> None:
        data = serializer.validated_data
        serializer.instance = submit_answer(
            owner=self.request.user,
            question=data["question"],
            text=data["text"],
        )


class InterviewFeedbackViewSet(OwnedReadOnlyViewSet):
    serializer_class = InterviewFeedbackSerializer
    filterset_fields = ["answer"]
    ordering_fields = ["created_at", "score"]

    def get_queryset(self) -> QuerySet[InterviewFeedback]:
        base = InterviewFeedback.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)
