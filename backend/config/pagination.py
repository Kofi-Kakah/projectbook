from django.db.models import Count, QuerySet, Window
from rest_framework.exceptions import NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class SingleQueryPageNumberPagination(PageNumberPagination):
    """PageNumberPagination using a SQL window COUNT(*) OVER() to avoid a separate COUNT query.

    Falls back to standard DRF pagination for Python lists, DISTINCT queries,
    or empty pages past page 1 so counts stay 100% exact.
    """

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 200

    def paginate_queryset(self, queryset, request, view=None):
        if (
            not isinstance(queryset, QuerySet)
            or queryset.query.distinct
            or queryset.query.group_by
        ):
            return super().paginate_queryset(queryset, request, view=view)

        page_size = self.get_page_size(request)
        if not page_size:
            return None

        page_number_raw = request.query_params.get(self.page_query_param, 1)
        if page_number_raw in self.last_page_strings:
            return super().paginate_queryset(queryset, request, view=view)
        try:
            page_number = int(page_number_raw)
        except (TypeError, ValueError) as exc:
            raise NotFound(self.invalid_page_message) from exc
        if page_number < 1:
            raise NotFound(self.invalid_page_message)

        offset = (page_number - 1) * page_size
        annotated = queryset.annotate(_window_total_count=Window(Count('pk')))
        items = list(annotated[offset:offset + page_size])

        if not items and page_number > 1:
            return super().paginate_queryset(queryset, request, view=view)

        total_count = items[0]._window_total_count if items else 0
        self.request = request
        self._single_query_count = total_count
        self._single_query_page = page_number
        self._single_query_page_size = page_size
        self._single_query_num_pages = (
            (total_count + page_size - 1) // page_size if total_count else 1
        )
        self.page = None
        return items

    def get_paginated_response(self, data):
        if getattr(self, 'page', None) is not None:
            return super().get_paginated_response(data)

        return Response({
            'count': self._single_query_count,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data,
        })

    def get_next_link(self):
        if getattr(self, 'page', None) is not None:
            return super().get_next_link()
        if self._single_query_page >= self._single_query_num_pages:
            return None
        from rest_framework.utils.urls import replace_query_param
        url = self.request.build_absolute_uri()
        return replace_query_param(
            url,
            self.page_query_param,
            self._single_query_page + 1,
        )

    def get_previous_link(self):
        if getattr(self, 'page', None) is not None:
            return super().get_previous_link()
        if self._single_query_page <= 1:
            return None
        from rest_framework.utils.urls import remove_query_param, replace_query_param
        url = self.request.build_absolute_uri()
        if self._single_query_page == 2:
            return remove_query_param(url, self.page_query_param)
        return replace_query_param(
            url,
            self.page_query_param,
            self._single_query_page - 1,
        )
