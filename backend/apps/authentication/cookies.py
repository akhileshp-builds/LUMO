"""Helpers for setting and clearing HttpOnly authentication cookies."""

from django.conf import settings
from rest_framework.response import Response


def set_auth_cookies(response: Response, *, access_token: str, refresh_token: str) -> None:
    """Attach HttpOnly access and refresh JWT cookies to the response."""
    access_max_age = int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds())
    refresh_max_age = int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())

    response.set_cookie(
        key=settings.AUTH_ACCESS_COOKIE_NAME,
        value=access_token,
        max_age=access_max_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path="/api/v1/",
    )
    response.set_cookie(
        key=settings.AUTH_REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=refresh_max_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path="/api/v1/auth/",
    )


def clear_auth_cookies(response: Response) -> None:
    """Delete HttpOnly access and refresh JWT cookies from the client."""
    response.delete_cookie(
        key=settings.AUTH_ACCESS_COOKIE_NAME,
        path="/api/v1/",
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
    response.delete_cookie(
        key=settings.AUTH_REFRESH_COOKIE_NAME,
        path="/api/v1/auth/",
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
