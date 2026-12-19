"""Production settings. Assumes TLS is terminated by Nginx, which sets X-Forwarded-Proto."""

from config.env import get_env

from .base import *  # noqa: F403

env = get_env()

DEBUG = False
API_DOCS_ENABLED = False

# Nginx terminates TLS and forwards the original scheme.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

SECURE_SSL_REDIRECT = env.SECURE_SSL_REDIRECT
SECURE_HSTS_SECONDS = env.SECURE_HSTS_SECONDS
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.SECURE_HSTS_SECONDS > 0
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
