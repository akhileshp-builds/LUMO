"""API views for personal usage summaries."""

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.common.permissions import IsActiveAccount
from apps.common.responses import success_response
from apps.usage.selectors import get_user_usage_summary


class UserUsageSummaryView(APIView):
    """Return aggregated token and cost metrics for the authenticated user."""

    permission_classes = [IsAuthenticated, IsActiveAccount]

    @extend_schema(summary="Get personal usage summary", tags=["Usage"])
    def get(self, request):
        period = request.query_params.get("period", "30d")
        summary = get_user_usage_summary(user=request.user, period=period)
        return success_response(data=summary, request=request)
