"""Shared DRF permission classes."""

from rest_framework.permissions import BasePermission

from apps.common.exceptions import AccountStatusError

ACCOUNT_STATUS_ERRORS = {
    "suspended": ("ACCOUNT_SUSPENDED", "Your account has been suspended."),
    "deactivated": ("ACCOUNT_DEACTIVATED", "Your account has been deactivated."),
    "pending_verification": (
        "ACCOUNT_PENDING_VERIFICATION",
        "Please verify your email address before continuing.",
    ),
}


def ensure_user_active(user) -> None:
    """Raise AccountStatusError if the user's account_status is not active."""
    if user.account_status != "active" or not user.is_active:
        code, message = ACCOUNT_STATUS_ERRORS.get(
            user.account_status,
            ("ACCOUNT_SUSPENDED", "Your account is not active."),
        )
        raise AccountStatusError(message=message, code=code)


class IsActiveAccount(BasePermission):
    """Permit access only when the authenticated user has an active account status."""

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        ensure_user_active(user)
        return True
