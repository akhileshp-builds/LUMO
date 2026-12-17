"""URL routing for usage summary endpoints."""

from django.urls import path

from apps.usage.views import UserUsageSummaryView

urlpatterns = [
    path("summary/", UserUsageSummaryView.as_view(), name="usage-summary"),
]
