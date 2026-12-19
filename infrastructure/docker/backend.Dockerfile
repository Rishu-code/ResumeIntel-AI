# syntax=docker/dockerfile:1
# Backend image: Django API + Celery worker. Build context is the repository root.
#   Development:  target "dev"   (runserver, code bind-mounted by docker-compose.yml)
#   Production:   target "prod"  (gunicorn, collected static files, non-root user)

ARG PYTHON_VERSION=3.12
ARG UV_VERSION=0.12.19

FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv

FROM python:${PYTHON_VERSION}-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/backend/.venv \
    PATH="/app/backend/.venv/bin:$PATH"

COPY --from=uv /uv /uvx /usr/local/bin/

WORKDIR /app/backend

# Install locked dependencies first so this layer is cached until the lock file changes.
COPY backend/.python-version backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

# Application code.
COPY backend/ ./

# ---------------------------------------------------------------- development
FROM base AS dev

ENV DJANGO_SETTINGS_MODULE=config.settings.development
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# ---------------------------------------------------------------- production
FROM base AS prod

ENV DJANGO_SETTINGS_MODULE=config.settings.production

# collectstatic needs settings to import; a throw-away key is used only for this build step.
RUN DJANGO_SECRET_KEY=build-time-only-key-not-used-at-runtime-0123456789abcdefghijklmnopqrstuvwxyz \
    python manage.py collectstatic --noinput

RUN groupadd --system app && useradd --system --gid app --home /app app \
    && chown -R app:app /app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz/', timeout=4).status == 200 else 1)"
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
