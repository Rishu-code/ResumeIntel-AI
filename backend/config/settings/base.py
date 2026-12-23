"""Settings shared by every environment. Environment-specific files import from here."""

from __future__ import annotations

from datetime import timedelta

from corsheaders.defaults import default_headers

from config.env import PROJECT_ROOT, get_env

env = get_env()

BASE_DIR = PROJECT_ROOT / "backend"

SECRET_KEY = env.DJANGO_SECRET_KEY.get_secret_value()
DEBUG = env.DJANGO_DEBUG
ALLOWED_HOSTS = env.allowed_hosts
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party
    "rest_framework",
    "django_filters",
    "drf_spectacular",
    "corsheaders",
    # Project
    "core.apps.CoreConfig",
    "apps.health.apps.HealthConfig",
    "apps.accounts",
    "apps.career",
    "apps.resumes",
    "apps.skills",
    "apps.knowledge",
    "apps.optimizer",
    "apps.jobs",
    "apps.analysis",
    "apps.interviews",
    "apps.github_analysis",
    "apps.portfolio",
    "apps.cover_letters",
    "apps.chatbot",
    "apps.subscriptions",
    "apps.payments",
    "apps.blog",
    "apps.seo",
    "apps.analytics",
    "apps.notifications",
]

# Custom user model (email login). Must be set before the first migration.
AUTH_USER_MODEL = "accounts.User"

MIDDLEWARE = [
    "core.middleware.RequestIDMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# --- Database (PostgreSQL with pgvector) -----------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env.POSTGRES_DB,
        "USER": env.POSTGRES_USER,
        "PASSWORD": env.POSTGRES_PASSWORD.get_secret_value(),
        "HOST": env.POSTGRES_HOST,
        "PORT": str(env.POSTGRES_PORT),
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {"connect_timeout": 5},
    },
}

# --- Cache (Redis) ----------------------------------------------------------
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env.REDIS_URL,
        "KEY_PREFIX": "resumeintel",
    },
}

# --- Authentication / i18n / static ----------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # Non-manifest storage: admin pages render in development without running collectstatic.
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

# --- CORS / CSRF ------------------------------------------------------------
CORS_ALLOWED_ORIGINS = env.cors_allowed_origins
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = (*default_headers, "x-request-id")
CORS_EXPOSE_HEADERS = ["X-Request-ID"]
CSRF_TRUSTED_ORIGINS = env.cors_allowed_origins

# --- Django REST Framework --------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_VERSIONING_CLASS": "rest_framework.versioning.URLPathVersioning",
    "DEFAULT_VERSION": "v1",
    "ALLOWED_VERSIONS": ["v1"],
    "VERSION_PARAM": "version",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "core.exceptions.custom_exception_handler",
    "DEFAULT_RENDERER_CLASSES": ["core.renderers.EnvelopeJSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.accounts.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticatedOrReadOnly"],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    # Global limits plus scoped limits for expensive or abuse-prone endpoints.
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/min",
        "user": "1000/min",
        "auth": "10/min",
        "analysis": "30/hour",
        "chat": "120/hour",
        "feedback": "10/hour",
        "uploads": "60/hour",
        "export": "5/hour",
        "guest_analysis": "10/hour",
        "portfolio": "10/hour",
        "github": "10/hour",
        "cover_letter": "60/hour",
    },
    "UNAUTHENTICATED_USER": None,
}

# Data retention windows (days). `manage.py purge_expired_data` reports by default and
# deletes only with --execute. Owners' active records are never purged by this command.
DATA_RETENTION = {
    "audit_log_days": 365,
    "notification_days": 90,  # read notifications only
    "chat_message_days": 365,
    "agent_execution_days": 90,
    "deleted_resume_days": 30,  # soft-deleted resumes are removed after this window
}

SPECTACULAR_SETTINGS = {
    "TITLE": "ResumeIntel AI API",
    "DESCRIPTION": "Resume analysis, ATS scoring, job matching and career intelligence.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    # Named choice sets for resume workflows. Without these names, the generic field names collide.
    "ENUM_NAME_OVERRIDES": {
        "ResumeParseJobStatusEnum": "apps.resumes.models.ResumeParseJob.Status",
        "ResumeVersionSourceEnum": "apps.resumes.models.ResumeVersion.Source",
        "ResumeSectionKindEnum": "apps.resumes.models.ResumeSection.Kind",
        "ResumeAnalysisStatusEnum": "apps.analysis.models.ResumeAnalysis.Status",
        "JobMatchStatusEnum": "apps.jobs.models.JobMatch.Status",
    },
}

# --- Resume parsing ---------------------------------------------------------
RESUME_UPLOAD_ROOT = env.RESUME_UPLOAD_ROOT or str(BASE_DIR.parent / "private_uploads" / "resumes")
RESUME_MAX_UPLOAD_BYTES = env.RESUME_MAX_UPLOAD_BYTES
RESUME_MAX_PAGES = env.RESUME_MAX_PAGES
RESUME_REPORT_ROOT = env.RESUME_REPORT_ROOT or str(BASE_DIR.parent / "private_uploads" / "reports")
RESUME_OCR_ENABLED = env.RESUME_OCR_ENABLED
RESUME_NLP_ENABLED = env.RESUME_NLP_ENABLED
SPACY_MODEL = env.SPACY_MODEL

# --- Celery -----------------------------------------------------------------
CELERY_BROKER_URL = env.REDIS_URL
CELERY_RESULT_BACKEND = env.REDIS_URL
CELERY_TASK_ALWAYS_EAGER = env.CELERY_TASK_ALWAYS_EAGER
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_DEFAULT_QUEUE = "default"
CELERY_TASK_SOFT_TIME_LIMIT = 240
CELERY_TASK_TIME_LIMIT = 300
CELERY_TIMEZONE = "UTC"
CELERY_RESULT_EXPIRES = timedelta(hours=1)

# --- AI (read by ai.config) -------------------------------------------------
GEMINI_API_KEY = env.GEMINI_API_KEY.get_secret_value() if env.GEMINI_API_KEY else None
GEMINI_MODEL = env.GEMINI_MODEL
EMBEDDING_MODEL = env.EMBEDDING_MODEL
LANGSMITH_TRACING = env.LANGSMITH_TRACING

# --- Accounts, sessions and email (Phase 5) ---------------------------------
# Sessions are the access credential: an HttpOnly cookie, sliding idle timeout, and an
# absolute limit from login that refresh cannot extend.
SESSION_COOKIE_AGE = 3 * 24 * 3600  # idle timeout (seconds), renewed on every request
SESSION_SAVE_EVERY_REQUEST = True
SESSION_ABSOLUTE_MAX_AGE = 30 * 24 * 3600  # hard limit from login (seconds)
PASSWORD_RESET_TIMEOUT = 3600  # reset links expire after one hour
EMAIL_VERIFICATION_TIMEOUT = 48 * 3600  # verification links expire after 48 hours
LOGIN_LOCKOUT_ATTEMPTS = 5  # failed logins per email before a temporary lockout
LOGIN_LOCKOUT_SECONDS = 15 * 60
OAUTH_STATE_MAX_AGE = 600  # seconds a Google sign-in may take from start to callback
GUEST_ANALYSIS_LIMITS = {
    "per_token_per_day": 3,  # per guest browser
    "per_ip_per_day": 20,  # per client address, hashed
    "retention_hours": 24,  # guest resume text is deleted after this
}

EMAIL_BACKEND = env.EMAIL_BACKEND
EMAIL_HOST = env.EMAIL_HOST
EMAIL_PORT = env.EMAIL_PORT
EMAIL_HOST_USER = env.EMAIL_HOST_USER
EMAIL_HOST_PASSWORD = env.EMAIL_HOST_PASSWORD.get_secret_value() if env.EMAIL_HOST_PASSWORD else ""
EMAIL_USE_TLS = env.EMAIL_USE_TLS
DEFAULT_FROM_EMAIL = env.DEFAULT_FROM_EMAIL
FRONTEND_BASE_URL = env.FRONTEND_BASE_URL.rstrip("/")

GOOGLE_CLIENT_ID = env.GOOGLE_CLIENT_ID
GOOGLE_CLIENT_SECRET = (
    env.GOOGLE_CLIENT_SECRET.get_secret_value() if env.GOOGLE_CLIENT_SECRET else ""
)
GOOGLE_REDIRECT_URI = env.GOOGLE_REDIRECT_URI

# --- Security defaults (overridden in production) ---------------------------
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False  # the SPA reads the CSRF cookie when it needs to send unsafe requests
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# --- Feature flags ----------------------------------------------------------
API_DOCS_ENABLED = env.API_DOCS_ENABLED

# --- Logging ----------------------------------------------------------------
LOG_LEVEL = env.LOG_LEVEL
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "core.logging.RequestIdFilter"},
    },
    "formatters": {
        "standard": {
            "format": "%(asctime)s %(levelname)s [%(request_id)s] %(name)s: %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["request_id"],
            "formatter": "standard",
        },
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
    "loggers": {
        "django": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
        "celery": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
        "apps": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
        "core": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
        "ai": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
    },
}

# --- Feature flags -----------------------------------------------------------
# GitHub consistency analysis needs legal sign-off and a consent design (TASKS.md, Phase 3).
# Creation is refused until the flag is switched on.
FEATURE_GITHUB_ANALYSIS = False
GITHUB_CONSENT_VERSION = "draft-1"  # replace with the approved consent text version
GITHUB_API_TOKEN = env.GITHUB_API_TOKEN.get_secret_value()  # optional, public read only
