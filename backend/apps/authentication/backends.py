"""Cookie-based JWT authentication backend with CSRF enforcement."""

from django.conf import settings
from rest_framework.authentication import CSRFCheck
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

from apps.common.permissions import ensure_user_active


def enforce_csrf(request) -> None:
    """Enforce Django CSRF validation for cookie-authenticated unsafe requests."""

    def dummy_get_response(_request):
        return None

    check = CSRFCheck(dummy_get_response)
    check.process_request(request)
    reason = check.process_view(request, None, (), {})
    if reason:
        raise PermissionDenied(f"CSRF Failed: {reason}")


class CookieJWTAuthentication(JWTAuthentication):
    """Authenticate requests using the HttpOnly JWT access cookie and enforce CSRF."""

    def authenticate(self, request):
        raw_token = request.COOKIES.get(settings.AUTH_ACCESS_COOKIE_NAME)
        if not raw_token:
            return None

        enforce_csrf(request)

        try:
            validated_token = self.get_validated_token(raw_token)
        except (InvalidToken, TokenError) as exc:
            raise AuthenticationFailed("Invalid or expired session token.") from exc

        user = self.get_user(validated_token)
        ensure_user_active(user)

        token_version = validated_token.get("token_version")
        if token_version != user.token_version:
            raise AuthenticationFailed("Session has been invalidated. Please sign in again.")

        return user, validated_token
