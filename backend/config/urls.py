"""Root URL configuration.

- /healthz/                 unversioned liveness probe for Docker, Nginx and load balancers
- /api/<version>/...        versioned API (see config/api_urls.py)
- /admin/                   Django admin
"""

from django.contrib import admin
from django.urls import include, path

from apps.health.views import LivenessView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz/", LivenessView.as_view(), name="healthz"),
    path("api/<str:version>/", include("config.api_urls")),
]
