"""Root URL configuration for Lumo backend."""

from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path(
        "api/v1/",
        include(
            (
                [
                    path("", include("apps.common.urls")),
                    path("", include("apps.users.urls")),
                    path("auth/", include("apps.authentication.urls")),
                    path("conversations/", include("apps.conversations.urls")),
                    path("conversations/", include("apps.messages.urls")),
                    path("usage/", include("apps.usage.urls")),
                    path("schema/", SpectacularAPIView.as_view(), name="schema"),
                    path(
                        "docs/",
                        SpectacularSwaggerView.as_view(url_name="v1:schema"),
                        name="swagger-ui",
                    ),
                ],
                "v1",
            ),
            namespace="v1",
        ),
    ),
]
