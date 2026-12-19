"""Upload and parse rate limit. Uses the `uploads` rate from settings, per user."""

from rest_framework.throttling import UserRateThrottle


class ResumeUploadThrottle(UserRateThrottle):
    scope = "uploads"
