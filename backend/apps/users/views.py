"""API views for user profile, settings, and available AI models."""

from dataclasses import asdict

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.ai_providers.registry import get_provider_registry
from apps.common.permissions import IsActiveAccount
from apps.common.responses import success_response
from apps.users.serializers import (
    UpdateUserProfileSerializer,
    UserSerializer,
    UserSettingsSerializer,
)
from apps.users.services import (
    get_or_create_user_settings,
    update_user_profile,
    update_user_settings,
)


class UserMeView(APIView):
    """Retrieve or update permitted profile fields for the authenticated user."""

    permission_classes = [IsAuthenticated, IsActiveAccount]

    @extend_schema(summary="Get user profile", tags=["Profile"])
    def get(self, request):
        return success_response(
            data=UserSerializer(request.user).data,
            request=request,
        )

    @extend_schema(
        summary="Update user profile",
        request=UpdateUserProfileSerializer,
        tags=["Profile"],
    )
    def patch(self, request):
        serializer = UpdateUserProfileSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        if "full_name" in serializer.validated_data:
            update_user_profile(
                user=request.user,
                full_name=serializer.validated_data["full_name"],
            )

        return success_response(
            data=UserSerializer(request.user).data,
            request=request,
        )


class UserSettingsView(APIView):
    """Retrieve or partially update authenticated user's preferences."""

    permission_classes = [IsAuthenticated, IsActiveAccount]

    @extend_schema(summary="Get user settings", tags=["Settings"])
    def get(self, request):
        user_settings = get_or_create_user_settings(request.user)
        return success_response(
            data=UserSettingsSerializer(user_settings).data,
            request=request,
        )

    @extend_schema(
        summary="Update user settings",
        request=UserSettingsSerializer,
        tags=["Settings"],
    )
    def patch(self, request):
        serializer = UserSettingsSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_user_settings(request.user, **serializer.validated_data)
        return success_response(
            data=UserSettingsSerializer(updated).data,
            request=request,
        )


class ModelCatalogView(APIView):
    """List AI models currently supported by the configured ProviderRegistry."""

    permission_classes = [IsAuthenticated, IsActiveAccount]

    @extend_schema(summary="List available AI models", tags=["Models"])
    def get(self, request):
        registry = get_provider_registry()
        models_data = [asdict(spec) for spec in registry.list_models()]
        return success_response(data=models_data, request=request)
