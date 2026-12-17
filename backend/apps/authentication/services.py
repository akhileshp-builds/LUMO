"""Authentication domain services."""

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.exceptions import (
    AuthenticationFailedError,
    ConflictError,
    InvalidTokenError,
)
from apps.common.permissions import ensure_user_active
from apps.users.models import CustomUser
from apps.users.services import get_or_create_user_settings


def issue_tokens_for_user(user: CustomUser) -> tuple[str, str]:
    """Generate a JWT (access, refresh) pair embedding user's current token_version."""
    refresh = RefreshToken.for_user(user)
    refresh["token_version"] = user.token_version
    refresh["role"] = user.role
    access = refresh.access_token
    access["token_version"] = user.token_version
    access["role"] = user.role
    return str(access), str(refresh)


@transaction.atomic
def register_user(*, email: str, password: str, full_name: str) -> tuple[CustomUser, str, str]:
    """Create a new CustomUser account if email is unique and issue JWT tokens."""
    normalized_email = email.strip().lower()
    if CustomUser.objects.filter(email__iexact=normalized_email).exists():
        raise ConflictError(
            message="An account with this email address already exists.",
            code="EMAIL_ALREADY_EXISTS",
        )

    try:
        user = CustomUser.objects.create_user(
            email=normalized_email,
            password=password,
            full_name=full_name.strip(),
        )
        get_or_create_user_settings(user)
    except IntegrityError as exc:
        raise ConflictError(
            message="An account with this email address already exists.",
            code="EMAIL_ALREADY_EXISTS",
        ) from exc

    access_token, refresh_token = issue_tokens_for_user(user)
    return user, access_token, refresh_token


def authenticate_user(*, email: str, password: str) -> tuple[CustomUser, str, str]:
    """Validate credentials and account status, update last_login, and issue tokens."""
    normalized_email = email.strip().lower()
    user = CustomUser.objects.filter(email__iexact=normalized_email).first()

    if user is None or not user.check_password(password):
        raise AuthenticationFailedError(message="Invalid email or password.")

    ensure_user_active(user)

    user.last_login = timezone.now()
    user.save(update_fields=["last_login", "updated_at"])

    access_token, refresh_token = issue_tokens_for_user(user)
    return user, access_token, refresh_token


def refresh_user_session(*, raw_refresh_token: str | None) -> tuple[str, str]:
    """Validate and rotate a refresh token cookie, returning a fresh token pair."""
    if not raw_refresh_token:
        raise AuthenticationFailedError(message="Refresh token is missing.")

    try:
        token = RefreshToken(raw_refresh_token)
    except TokenError as exc:
        raise AuthenticationFailedError(
            message="Session has expired. Please sign in again."
        ) from exc

    user_id = token.get(settings.SIMPLE_JWT["USER_ID_CLAIM"])
    user = CustomUser.objects.filter(id=user_id).first()
    if user is None:
        raise AuthenticationFailedError(message="User account not found.")

    ensure_user_active(user)

    if token.get("token_version") != user.token_version:
        raise AuthenticationFailedError(
            message="Session has been invalidated. Please sign in again."
        )

    try:
        token.blacklist()
    except AttributeError:
        pass
    except TokenError as exc:
        raise AuthenticationFailedError(message="Refresh token has already been used.") from exc

    return issue_tokens_for_user(user)


def logout_user(*, raw_refresh_token: str | None) -> None:
    """Blacklist the refresh token if provided and valid (idempotent)."""
    if not raw_refresh_token:
        return
    try:
        token = RefreshToken(raw_refresh_token)
        token.blacklist()
    except (TokenError, AttributeError):
        # Logout remains idempotent even if the token is already expired or blacklisted.
        return


def request_password_reset(*, email: str) -> None:
    """Send a password reset link if an active account exists for the given email."""
    normalized_email = email.strip().lower()
    user = CustomUser.objects.filter(email__iexact=normalized_email).first()
    if user is None or user.account_status in (
        CustomUser.AccountStatus.SUSPENDED,
        CustomUser.AccountStatus.DEACTIVATED,
    ):
        return

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    reset_url = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"

    subject = "Reset your Lumo password"
    body = (
        f"Hello {user.full_name or 'there'},\n\n"
        "We received a request to reset your Lumo password.\n"
        f"Reset link: {reset_url}\n\n"
        "If you did not request this, you can safely ignore this email.\n"
    )
    send_mail(
        subject=subject,
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


@transaction.atomic
def confirm_password_reset(*, uid: str, token: str, new_password: str) -> None:
    """Verify reset token, update password, and invalidate existing sessions."""
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = CustomUser.objects.select_for_update().filter(pk=user_id).first()
    except (TypeError, ValueError, OverflowError) as exc:
        raise InvalidTokenError(message="Invalid password reset link.") from exc

    if user is None or not default_token_generator.check_token(user, token):
        raise InvalidTokenError(message="Invalid or expired password reset token.")

    ensure_user_active(user)

    user.set_password(new_password)
    user.token_version += 1
    user.save(update_fields=["password", "token_version", "updated_at"])


@transaction.atomic
def change_user_password(
    *,
    user: CustomUser,
    current_password: str,
    new_password: str,
    raw_refresh_token: str | None = None,
) -> tuple[str, str]:
    """Verify current password, update password, bump token_version, and rotate session."""
    if not user.check_password(current_password):
        raise DRFValidationError({"current_password": ["Current password is incorrect."]})

    user.set_password(new_password)
    user.token_version += 1
    user.save(update_fields=["password", "token_version", "updated_at"])

    logout_user(raw_refresh_token=raw_refresh_token)
    return issue_tokens_for_user(user)
