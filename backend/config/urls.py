"""Root URL configuration.

- /healthz/                 unversioned liveness probe for Docker, Nginx and load balancers
- /api/v1/...               versioned API (see config/api_urls.py)
- /admin/                   Django admin
"""

from django.contrib import admin
from django.urls import include, path
from rest_framework.exceptions import NotFound
from rest_framework.views import APIView

from apps.health.views import LivenessView


class ApiNotFoundView(APIView):
    """Raises DRF NotFound so unknown API paths use the standard error envelope."""

    def initial(self, request, *args, **kwargs):  # runs inside DRF's exception handling
        raise NotFound()


urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz/", LivenessView.as_view(), name="healthz"),
    # Hard-coded v1 prefix: a captured <version> kwarg would be passed into every view
    # method. DRF falls back to DEFAULT_VERSION ("v1") when the kwarg is absent.
    path("api/v1/", include("config.api_urls")),
    # Any other /api/... path gets the standard error envelope instead of Django's HTML 404.
    path("api/<path:unmatched>", ApiNotFoundView.as_view()),
]
