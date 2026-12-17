"""System health check views."""

import logging

from django.db import DatabaseError, connections
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.common.responses import error_response, success_response

logger = logging.getLogger(__name__)


class HealthCheckView(APIView):
    """Verify API availability and PostgreSQL database connectivity."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Health check",
        description="Checks API availability and PostgreSQL database connectivity.",
        tags=["System"],
    )
    def get(self, request):
        """Execute a lightweight DB query and return health status."""
        try:
            with connections["default"].cursor() as cursor:
                cursor.execute("SELECT 1;")
                cursor.fetchone()
        except DatabaseError:
            logger.exception("Database health check failed")
            return error_response(
                code="DATABASE_UNAVAILABLE",
                message="Database connection check failed.",
                request=request,
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return success_response(
            data={
                "status": "ok",
                "database": "connected",
                "version": getattr(request, "version", "v1"),
            },
            request=request,
        )
