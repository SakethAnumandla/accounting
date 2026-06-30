from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel

from app.schemas.response import paginated_success_response, success_response
from app.utils.pagination import PaginatedResult

T = TypeVar("T", bound=BaseModel)


def to_success(data: Any, message: str):
    return success_response(data=data, message=message)


def to_paginated(
    result: PaginatedResult[Any],
    message: str,
    serializer: Callable[[Any], T],
):
    return paginated_success_response(
        data=[serializer(item) for item in result.items],
        page=result.page,
        page_size=result.page_size,
        total_records=result.total,
        message=message,
    )
