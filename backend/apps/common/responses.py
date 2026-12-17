"""Standardized API response envelope builders."""

from rest_framework import status
from rest_framework.response import Response


def get_request_id(request) -> str | None:
    """Extract request_id attached by RequestIDMiddleware if available."""
    return getattr(request, "request_id", None)


def success_response(
    data=None,
    *,
    request=None,
    meta: dict | None = None,
    status_code: int = status.HTTP_200_OK,
) -> Response:
    """Build a standard success JSON envelope."""
    envelope_meta = dict(meta or {})
    request_id = get_request_id(request)
    if request_id and "request_id" not in envelope_meta:
        envelope_meta["request_id"] = request_id

    return Response(
        {
            "success": True,
            "data": data,
            "meta": envelope_meta,
        },
        status=status_code,
    )


def error_response(
    *,
    code: str,
    message: str,
    details=None,
    request=None,
    status_code: int = status.HTTP_400_BAD_REQUEST,
) -> Response:
    """Build a standard error JSON envelope."""
    return Response(
        {
            "success": False,
            "error": {
                "code": code,
                "message": message,
                "details": details if details is not None else {},
                "request_id": get_request_id(request),
            },
        },
        status=status_code,
    )
