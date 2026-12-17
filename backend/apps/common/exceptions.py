"""Centralized exception hierarchy and DRF exception handler."""

import logging

from rest_framework import status
from rest_framework.exceptions import (
    AuthenticationFailed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    Throttled,
)
from rest_framework.exceptions import ValidationError as DRFValidationError

from apps.common.responses import error_response

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base exception for domain errors translated into standardized API error responses."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "BAD_REQUEST"
    default_message = "An error occurred while processing the request."

    def __init__(self, message: str | None = None, *, code: str | None = None, details=None):
        self.message = message or self.default_message
        self.code = code or self.default_code
        self.details = details if details is not None else {}
        super().__init__(self.message)


class AuthenticationFailedError(AppException):
    """Raised when credentials, session, or token validation fails."""

    status_code = status.HTTP_401_UNAUTHORIZED
    default_code = "AUTHENTICATION_FAILED"
    default_message = "Invalid credentials or expired session."


class AccountStatusError(AppException):
    """Raised when a user account is suspended, deactivated, or pending verification."""

    status_code = status.HTTP_403_FORBIDDEN
    default_code = "ACCOUNT_SUSPENDED"
    default_message = "Your account cannot access this service."


class PermissionDeniedError(AppException):
    """Raised when an authenticated user lacks permission for an action."""

    status_code = status.HTTP_403_FORBIDDEN
    default_code = "PERMISSION_DENIED"
    default_message = "You do not have permission to perform this action."


class ResourceNotFoundError(AppException):
    """Raised when a requested resource does not exist or is not accessible."""

    status_code = status.HTTP_404_NOT_FOUND
    default_code = "NOT_FOUND"
    default_message = "The requested resource was not found."


class ConflictError(AppException):
    """Raised when an operation violates a uniqueness or state conflict."""

    status_code = status.HTTP_409_CONFLICT
    default_code = "CONFLICT"
    default_message = "A conflict occurred with the current state of the resource."


class InvalidTokenError(AppException):
    """Raised when a password reset or session token is invalid or expired."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "INVALID_TOKEN"
    default_message = "The provided token is invalid or has expired."


class RateLimitExceededError(AppException):
    """Raised when a user exceeds rate or daily token/request quotas."""

    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_code = "RATE_LIMIT_EXCEEDED"
    default_message = "Usage limit exceeded. Please try again later."


class ServiceUnavailableError(AppException):
    """Raised when a required downstream dependency is unavailable."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_code = "SERVICE_UNAVAILABLE"
    default_message = "Service is temporarily unavailable."


def custom_exception_handler(exc, context):
    """Convert domain and DRF exceptions into the standardized API error envelope."""
    from rest_framework.views import exception_handler as drf_exception_handler

    request = context.get("request")

    if isinstance(exc, AppException):
        return error_response(
            code=exc.code,
            message=exc.message,
            details=exc.details,
            request=request,
            status_code=exc.status_code,
        )

    response = drf_exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled exception while processing request")
        return error_response(
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected internal error occurred.",
            request=request,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    code = "REQUEST_ERROR"
    message = "Request could not be processed."
    details = response.data

    if isinstance(exc, DRFValidationError):
        code = "VALIDATION_ERROR"
        message = "Validation failed."
    elif isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        code = "AUTHENTICATION_FAILED"
        message = str(exc.detail)
        details = {}
    elif isinstance(exc, PermissionDenied):
        code = "PERMISSION_DENIED"
        message = str(exc.detail)
        details = {}
    elif isinstance(exc, NotFound):
        code = "NOT_FOUND"
        message = str(exc.detail)
        details = {}
    elif isinstance(exc, Throttled):
        code = "RATE_LIMIT_EXCEEDED"
        message = "Too many requests. Please try again later."

    return error_response(
        code=code,
        message=message,
        details=details,
        request=request,
        status_code=response.status_code,
    )
