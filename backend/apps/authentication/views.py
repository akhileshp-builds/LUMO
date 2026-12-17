"""API views for cookie-based JWT authentication and password recovery."""

from django.conf import settings
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.authentication.cookies import clear_auth_cookies, set_auth_cookies
from apps.authentication.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
)
from apps.authentication.services import (
    authenticate_user,
    change_user_password,
    confirm_password_reset,
    logout_user,
    refresh_user_session,
    register_user,
    request_password_reset,
)
from apps.common.permissions import IsActiveAccount
from apps.common.responses import success_response
from apps.users.serializers import UserSerializer


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CSRFTokenView(APIView):
    """Ensure CSRF cookie is set and return token for cross-origin SPA requests."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(summary="Get CSRF token", tags=["Authentication"])
    def get(self, request):
        return success_response(
            data={"csrf_token": get_token(request)},
            request=request,
        )


@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    """Register a new user account and issue HttpOnly JWT cookies."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth_sensitive"

    @extend_schema(
        summary="Register user",
        request=RegisterSerializer,
        tags=["Authentication"],
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user, access_token, refresh_token = register_user(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            full_name=serializer.validated_data["full_name"],
        )

        response = success_response(
            data={"user": UserSerializer(user).data},
            request=request,
            status_code=status.HTTP_201_CREATED,
        )
        set_auth_cookies(response, access_token=access_token, refresh_token=refresh_token)
        return response


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    """Authenticate an existing user and issue HttpOnly JWT cookies."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth_sensitive"

    @extend_schema(
        summary="Login user",
        request=LoginSerializer,
        tags=["Authentication"],
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user, access_token, refresh_token = authenticate_user(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
        )

        response = success_response(
            data={"user": UserSerializer(user).data},
            request=request,
        )
        set_auth_cookies(response, access_token=access_token, refresh_token=refresh_token)
        return response


@method_decorator(csrf_protect, name="dispatch")
class RefreshTokenView(APIView):
    """Rotate HttpOnly refresh token cookie and issue a new access token cookie."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth_sensitive"

    @extend_schema(summary="Refresh session", tags=["Authentication"])
    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.AUTH_REFRESH_COOKIE_NAME)
        access_token, refresh_token = refresh_user_session(raw_refresh_token=raw_refresh)

        response = success_response(
            data={"refreshed": True},
            request=request,
        )
        set_auth_cookies(response, access_token=access_token, refresh_token=refresh_token)
        return response


@method_decorator(csrf_protect, name="dispatch")
class LogoutView(APIView):
    """Blacklist active refresh cookie and clear all authentication cookies."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(summary="Logout user", tags=["Authentication"])
    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.AUTH_REFRESH_COOKIE_NAME)
        logout_user(raw_refresh_token=raw_refresh)

        response = success_response(
            data={"logged_out": True},
            request=request,
        )
        clear_auth_cookies(response)
        return response


class CurrentUserView(APIView):
    """Return the currently authenticated active user's profile."""

    permission_classes = [IsAuthenticated, IsActiveAccount]

    @extend_schema(summary="Get current authenticated user", tags=["Authentication"])
    def get(self, request):
        return success_response(
            data={"user": UserSerializer(request.user).data},
            request=request,
        )


@method_decorator(csrf_protect, name="dispatch")
class PasswordResetRequestView(APIView):
    """Initiate a password reset email without exposing account existence."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "password_reset"

    @extend_schema(
        summary="Request password reset",
        request=PasswordResetRequestSerializer,
        tags=["Authentication"],
    )
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        request_password_reset(email=serializer.validated_data["email"])
        return success_response(
            data={
                "message": (
                    "If an account exists for that email, a password reset link has been sent."
                )
            },
            request=request,
        )


@method_decorator(csrf_protect, name="dispatch")
class PasswordResetConfirmView(APIView):
    """Confirm password reset token, update password, and clear existing cookies."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "password_reset"

    @extend_schema(
        summary="Confirm password reset",
        request=PasswordResetConfirmSerializer,
        tags=["Authentication"],
    )
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        confirm_password_reset(
            uid=serializer.validated_data["uid"],
            token=serializer.validated_data["token"],
            new_password=serializer.validated_data["new_password"],
        )

        response = success_response(
            data={"message": "Your password has been reset successfully."},
            request=request,
        )
        clear_auth_cookies(response)
        return response


class ChangePasswordView(APIView):
    """Change password for an authenticated user and rotate session cookies."""

    permission_classes = [IsAuthenticated, IsActiveAccount]
    throttle_scope = "auth_sensitive"

    @extend_schema(
        summary="Change password",
        request=ChangePasswordSerializer,
        tags=["Authentication"],
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"user": request.user},
        )
        serializer.is_valid(raise_exception=True)

        raw_refresh = request.COOKIES.get(settings.AUTH_REFRESH_COOKIE_NAME)
        access_token, refresh_token = change_user_password(
            user=request.user,
            current_password=serializer.validated_data["current_password"],
            new_password=serializer.validated_data["new_password"],
            raw_refresh_token=raw_refresh,
        )

        response = success_response(
            data={"message": "Password changed successfully."},
            request=request,
        )
        set_auth_cookies(response, access_token=access_token, refresh_token=refresh_token)
        return response
