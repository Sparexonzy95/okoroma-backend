import math
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class StandardPagination(PageNumberPagination):
    page_query_param = "page"
    page_size_query_param = "pageSize"
    page_size = 20
    max_page_size = 100

    def get_paginated_response(self, data):
        total = self.page.paginator.count
        page_size = self.get_page_size(self.request) or self.page_size
        page_count = math.ceil(total / page_size) if total else 0
        return Response(
            {
                "items": data,
                "pagination": {
                    "page": self.page.number,
                    "page_size": page_size,
                    "total": total,
                    "page_count": page_count,
                },
            }
        )

    def get_paginated_response_schema(self, schema):
        return {
            "type": "object",
            "properties": {
                "items": schema,
                "pagination": {
                    "type": "object",
                    "properties": {
                        "page": {"type": "integer", "example": 1},
                        "pageSize": {"type": "integer", "example": 20},
                        "total": {"type": "integer", "example": 42},
                        "pageCount": {"type": "integer", "example": 3},
                    },
                    "required": ["page", "pageSize", "total", "pageCount"],
                },
            },
            "required": ["items", "pagination"],
        }
