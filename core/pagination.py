from typing import Any

from drf_standardized_responses.pagination import StandardPagination


class Pagination(StandardPagination):
    """Page number pagination whose documented schema matches its responses."""

    def get_paginated_response_schema(self, schema: dict[str, Any]) -> dict[str, Any]:
        link = {"type": "string", "format": "uri", "nullable": True}
        pagination = {
            "next": link,
            "previous": link,
            "count": {"type": "integer"},
            "current_page": {"type": "integer"},
            "total_pages": {"type": "integer"},
            "page_size": {"type": "integer"},
        }
        return {
            "type": "object",
            "required": ["success", "message", "data", "meta"],
            "properties": {
                "success": {"type": "boolean", "enum": [True]},
                "message": {"type": "string"},
                "data": schema,
                "meta": {
                    "type": "object",
                    "required": ["pagination"],
                    "properties": {
                        "pagination": {
                            "type": "object",
                            "required": list(pagination),
                            "properties": pagination,
                        }
                    },
                },
            },
        }
