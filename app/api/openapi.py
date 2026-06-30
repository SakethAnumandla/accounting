from typing import Any

STANDARD_RESPONSES: dict[int | str, dict[str, Any]] = {
    400: {
        "description": "Bad request.",
        "content": {
            "application/json": {
                "example": {
                    "success": False,
                    "message": "Invalid request.",
                    "data": None,
                    "meta": {},
                    "errors": [{"field": "field_name", "message": "Invalid value."}],
                }
            }
        },
    },
    404: {
        "description": "Resource not found.",
        "content": {
            "application/json": {
                "example": {
                    "success": False,
                    "message": "Resource not found.",
                    "data": None,
                    "meta": {},
                    "errors": [],
                }
            }
        },
    },
    422: {
        "description": "Validation error.",
        "content": {
            "application/json": {
                "example": {
                    "success": False,
                    "message": "Validation failed.",
                    "data": None,
                    "meta": {},
                    "errors": [{"field": "body.field", "message": "Field required."}],
                }
            }
        },
    },
    500: {
        "description": "Internal server error.",
        "content": {
            "application/json": {
                "example": {
                    "success": False,
                    "message": "An unexpected error occurred.",
                    "data": None,
                    "meta": {},
                    "errors": [],
                }
            }
        },
    },
}


def success_example(data: Any, message: str = "Request completed successfully.") -> dict:
    return {
        "success": True,
        "message": message,
        "data": data,
        "meta": {},
        "errors": [],
    }


def paginated_example(
    data: list[Any],
    *,
    page: int = 1,
    page_size: int = 20,
    total_records: int = 0,
    message: str = "Request completed successfully.",
) -> dict:
    total_pages = (total_records + page_size - 1) // page_size if total_records else 0
    return {
        "success": True,
        "message": message,
        "data": data,
        "meta": {
            "page": page,
            "page_size": page_size,
            "total_records": total_records,
            "total_pages": total_pages,
        },
        "errors": [],
    }
