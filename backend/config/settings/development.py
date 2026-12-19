"""Local development settings. Enables debug tooling; never used in production."""

from config.env import get_env

from .base import *  # noqa: F403

env = get_env()

DEBUG = True
API_DOCS_ENABLED = True

# Keep `backend` (Docker service name) and `localhost` both valid in development.
ALLOWED_HOSTS = env.allowed_hosts or ["localhost", "127.0.0.1", "backend"]
