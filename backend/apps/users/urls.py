"""URL routing for user profile, settings, and model catalog endpoints."""

from django.urls import path

from apps.users.views import ModelCatalogView, UserMeView, UserSettingsView

urlpatterns = [
    path("users/me/", UserMeView.as_view(), name="user-me"),
    path("settings/", UserSettingsView.as_view(), name="user-settings"),
    path("models/", ModelCatalogView.as_view(), name="models-list"),
]
