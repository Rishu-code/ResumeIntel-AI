"""URLs mounted under /api/<version>/. DRF's URLPathVersioning validates <version>.

Every resource is registered on one router so the full surface is visible in one place.
Ownership is enforced inside each viewset's queryset, not by the URL layout.
"""

from django.conf import settings
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from apps.accounts.urls import urlpatterns as account_urls
from apps.analysis.agent_views import ResumePipelineView
from apps.analysis.dashboard_views import DashboardAnalyticsView, DashboardOverviewView
from apps.analysis.guest_views import GuestAnalysisDetailView, GuestAnalysisView
from apps.analysis.heatmap_views import ResumeCompareView, ResumeHeatmapView
from apps.analysis.report_views import ReportDownloadView, ResumeReportsView
from apps.analysis.resume_views import (
    ResumeAnalysisView,
    ResumeAnalyzeView,
    ResumeIssuesView,
    ResumeRecommendationsView,
    ResumeScoresView,
)
from apps.analysis.trend_views import ResumeTrendView
from apps.analysis.twin_views import ResumeEvidenceView, ResumeTwinView
from apps.analysis.views import (
    AgentExecutionViewSet,
    ResumeAnalysisViewSet,
    ResumeRecommendationViewSet,
)
from apps.analytics.views import UserFeedbackViewSet
from apps.blog.views import BlogCategoryViewSet, BlogPostViewSet, BlogTagViewSet
from apps.career.intelligence_views import (
    GoalCycleView,
    GoalProgressView,
    ImprovementGoalViewSet,
    RoadmapGenerateView,
)
from apps.career.plan_views import LearningPlanView
from apps.career.views import CareerProfileView, CareerRoadmapViewSet, RoadmapMilestoneViewSet
from apps.chatbot.views import ChatConversationViewSet, ChatMessageViewSet
from apps.cover_letters.views import CoverLetterViewSet
from apps.github_analysis.views import GitHubAnalysisViewSet
from apps.interviews.practice_views import (
    InterviewAnswerView,
    InterviewCompleteView,
    InterviewFeedbackView,
    InterviewHistoryView,
    InterviewStartView,
    InterviewStateView,
    InterviewTranscriptView,
    RecruiterSimulationViewSet,
)
from apps.interviews.views import (
    InterviewAnswerViewSet,
    InterviewFeedbackViewSet,
    InterviewQuestionViewSet,
    InterviewSessionViewSet,
)
from apps.jobs.views import (
    JobCompareView,
    JobDescriptionViewSet,
    JobMatchViewSet,
    SkillGapViewSet,
)
from apps.knowledge.views import KnowledgeSearchView, KnowledgeSourceListView
from apps.notifications.views import NotificationViewSet
from apps.optimizer.views import (
    ApplyRunView,
    CompareRunView,
    ExportVersionView,
    RunDetailView,
    RunListCreateView,
    SuggestionDecisionView,
)
from apps.payments.views import PaymentViewSet
from apps.portfolio.views import PortfolioAnalysisViewSet
from apps.resumes.views import (
    ResumeParseJobViewSet,
    ResumeSectionViewSet,
    ResumeVersionViewSet,
    ResumeViewSet,
)
from apps.seo.views import RedirectViewSet, RolePageViewSet, SEOPageViewSet, SitemapEntriesView
from apps.skills.views import SkillViewSet, UserSkillViewSet
from apps.subscriptions.views import SubscriptionViewSet, UsageRecordViewSet

router = DefaultRouter()
router.register("resumes", ResumeViewSet, basename="resume")
router.register("resume-versions", ResumeVersionViewSet, basename="resume-version")
router.register("resume-sections", ResumeSectionViewSet, basename="resume-section")
router.register("resume-parse-jobs", ResumeParseJobViewSet, basename="resume-parse-job")
router.register("analyses", ResumeAnalysisViewSet, basename="analysis")
router.register("recommendations", ResumeRecommendationViewSet, basename="recommendation")
router.register("agent-executions", AgentExecutionViewSet, basename="agent-execution")
router.register("skills", SkillViewSet, basename="skill")
router.register("user-skills", UserSkillViewSet, basename="user-skill")
router.register("job-descriptions", JobDescriptionViewSet, basename="job-description")
router.register("job-matches", JobMatchViewSet, basename="job-match")
router.register("skill-gaps", SkillGapViewSet, basename="skill-gap")
router.register("career/roadmaps", CareerRoadmapViewSet, basename="career-roadmap")
router.register("career/milestones", RoadmapMilestoneViewSet, basename="roadmap-milestone")
router.register("career/goals", ImprovementGoalViewSet, basename="improvement-goal")
router.register("interview-sessions", InterviewSessionViewSet, basename="interview-session")
router.register("interview-questions", InterviewQuestionViewSet, basename="interview-question")
router.register("interview-answers", InterviewAnswerViewSet, basename="interview-answer")
router.register("interview-feedback", InterviewFeedbackViewSet, basename="interview-feedback")
router.register(
    "recruiter-simulations", RecruiterSimulationViewSet, basename="recruiter-simulation"
)
router.register("github-analyses", GitHubAnalysisViewSet, basename="github-analysis")
router.register("portfolio-analyses", PortfolioAnalysisViewSet, basename="portfolio-analysis")
router.register("cover-letters", CoverLetterViewSet, basename="cover-letter")
router.register("chat/conversations", ChatConversationViewSet, basename="chat-conversation")
router.register("chat/messages", ChatMessageViewSet, basename="chat-message")
router.register("subscriptions", SubscriptionViewSet, basename="subscription")
router.register("usage", UsageRecordViewSet, basename="usage")
router.register("payments", PaymentViewSet, basename="payment")
router.register("blog/posts", BlogPostViewSet, basename="blog-post")
router.register("blog/categories", BlogCategoryViewSet, basename="blog-category")
router.register("blog/tags", BlogTagViewSet, basename="blog-tag")
router.register("seo/pages", SEOPageViewSet, basename="seo-page")
router.register("seo/redirects", RedirectViewSet, basename="redirect")
router.register("seo/role-pages", RolePageViewSet, basename="role-page")
router.register("feedback", UserFeedbackViewSet, basename="feedback")
router.register("notifications", NotificationViewSet, basename="notification")

urlpatterns = [
    path("", include("apps.health.urls")),
    *account_urls,
    path("interviews/start/", InterviewStartView.as_view(), name="interview-start"),
    path("interviews/history/", InterviewHistoryView.as_view(), name="interview-history"),
    path("interviews/<uuid:pk>/", InterviewStateView.as_view(), name="interview-state"),
    path(
        "interviews/<uuid:pk>/answer/",
        InterviewAnswerView.as_view(),
        name="interview-answer-practice",
    ),
    path(
        "interviews/<uuid:pk>/complete/",
        InterviewCompleteView.as_view(),
        name="interview-complete",
    ),
    path(
        "interviews/<uuid:pk>/feedback/",
        InterviewFeedbackView.as_view(),
        name="interview-feedback-report",
    ),
    path(
        "interviews/<uuid:pk>/transcript/",
        InterviewTranscriptView.as_view(),
        name="interview-transcript",
    ),
    path("guest/analyses/", GuestAnalysisView.as_view(), name="guest-analyses"),
    path(
        "guest/analyses/<uuid:pk>/",
        GuestAnalysisDetailView.as_view(),
        name="guest-analysis-detail",
    ),
    path("knowledge/sources/", KnowledgeSourceListView.as_view(), name="knowledge-sources"),
    path("knowledge/search/", KnowledgeSearchView.as_view(), name="knowledge-search"),
    path("career/profile/", CareerProfileView.as_view(), name="career-profile"),
    path("career/learning-plans/", LearningPlanView.as_view(), name="career-learning-plan"),
    path("seo/sitemap-entries/", SitemapEntriesView.as_view(), name="seo-sitemap-entries"),
    path("career/goals/<uuid:pk>/cycles/", GoalCycleView.as_view(), name="career-goal-cycles"),
    path(
        "career/goals/<uuid:pk>/progress/", GoalProgressView.as_view(), name="career-goal-progress"
    ),
    path(
        "career/roadmaps/<uuid:pk>/generate/",
        RoadmapGenerateView.as_view(),
        name="career-roadmap-generate",
    ),
    # Job matching paths from the product spec. They reuse the job and match viewsets.
    path(
        "jobs/",
        JobDescriptionViewSet.as_view({"get": "list", "post": "create"}),
        name="jobs-list",
    ),
    path(
        "jobs/match/",
        JobMatchViewSet.as_view({"post": "create"}),
        name="jobs-match",
    ),
    path(
        "jobs/matches/",
        JobMatchViewSet.as_view({"get": "list"}),
        name="jobs-matches",
    ),
    path(
        "jobs/matches/<uuid:pk>/",
        JobMatchViewSet.as_view({"get": "retrieve"}),
        name="jobs-match-detail",
    ),
    path("jobs/compare/", JobCompareView.as_view(), name="jobs-compare"),
    path("resumes/<uuid:pk>/twin/", ResumeTwinView.as_view(), name="resume-twin"),
    path("optimizations/", RunListCreateView.as_view(), name="optimizations"),
    path("optimizations/<uuid:pk>/", RunDetailView.as_view(), name="optimization-detail"),
    path("optimizations/<uuid:pk>/apply/", ApplyRunView.as_view(), name="optimization-apply"),
    path("optimizations/<uuid:pk>/compare/", CompareRunView.as_view(), name="optimization-compare"),
    path(
        "optimizations/suggestions/<uuid:pk>/",
        SuggestionDecisionView.as_view(),
        name="optimization-suggestion",
    ),
    path(
        "resume-versions/<uuid:pk>/export/",
        ExportVersionView.as_view(),
        name="resume-version-export",
    ),
    path("resumes/<uuid:pk>/evidence/", ResumeEvidenceView.as_view(), name="resume-evidence"),
    path("resumes/<uuid:pk>/trend/", ResumeTrendView.as_view(), name="resume-trend"),
    path(
        "resumes/<uuid:pk>/agent-pipeline/",
        ResumePipelineView.as_view(),
        name="resume-agent-pipeline",
    ),
    path(
        "jobs/<uuid:pk>/",
        JobDescriptionViewSet.as_view(
            {"get": "retrieve", "patch": "partial_update", "delete": "destroy"}
        ),
        name="jobs-detail",
    ),
    path("resumes/<uuid:pk>/analyze/", ResumeAnalyzeView.as_view(), name="resume-analyze"),
    path("resumes/<uuid:pk>/reports/", ResumeReportsView.as_view(), name="resume-reports"),
    path("resumes/<uuid:pk>/heatmap/", ResumeHeatmapView.as_view(), name="resume-heatmap"),
    path("resumes/<uuid:pk>/compare/", ResumeCompareView.as_view(), name="resume-compare"),
    path("reports/<uuid:pk>/download/", ReportDownloadView.as_view(), name="report-download"),
    path("dashboard/overview/", DashboardOverviewView.as_view(), name="dashboard-overview"),
    path("dashboard/analytics/", DashboardAnalyticsView.as_view(), name="dashboard-analytics"),
    path("resumes/<uuid:pk>/analysis/", ResumeAnalysisView.as_view(), name="resume-analysis"),
    path("resumes/<uuid:pk>/scores/", ResumeScoresView.as_view(), name="resume-scores"),
    path("resumes/<uuid:pk>/issues/", ResumeIssuesView.as_view(), name="resume-issues"),
    path(
        "resumes/<uuid:pk>/recommendations/",
        ResumeRecommendationsView.as_view(),
        name="resume-recommendations",
    ),
    path("", include(router.urls)),
]

if settings.API_DOCS_ENABLED:
    urlpatterns += [
        path("schema/", SpectacularAPIView.as_view(), name="schema"),
        path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
        path("redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    ]
