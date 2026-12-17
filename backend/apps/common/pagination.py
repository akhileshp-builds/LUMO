"""Standard pagination classes producing API-envelope-compatible metadata."""

from rest_framework.pagination import PageNumberPagination

from apps.common.responses import success_response


class StandardPagePagination(PageNumberPagination):
    """Page-number pagination supporting configurable page_size up to 100."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_paginated_response(self, data):
        """Return serialized items inside the standard success JSON envelope."""
        return success_response(
            data=data,
            request=self.request,
            meta={
                "pagination": {
                    "count": self.page.paginator.count,
                    "next": self.get_next_link(),
                    "previous": self.get_previous_link(),
                    "page": self.page.number,
                    "page_size": self.get_page_size(self.request),
                    "total_pages": self.page.paginator.num_pages,
                }
            },
        )
