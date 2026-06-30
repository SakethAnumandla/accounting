import math
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total_records: int
    total_pages: int


class APIResponse(BaseModel, Generic[T]):
    success: bool
    message: str
    data: T | None = None
    meta: dict[str, Any] = Field(default_factory=dict)
    errors: list[Any] = Field(default_factory=list)


def success_response(
    data: T | None = None,
    message: str = "Request completed successfully.",
    meta: dict[str, Any] | None = None,
) -> APIResponse[T]:
    return APIResponse(
        success=True,
        message=message,
        data=data,
        meta=meta or {},
    )


def paginated_success_response(
    data: list[Any],
    *,
    page: int,
    page_size: int,
    total_records: int,
    message: str = "Request completed successfully.",
    extra_meta: dict[str, Any] | None = None,
) -> APIResponse[list[Any]]:
    total_pages = math.ceil(total_records / page_size) if total_records else 0
    meta: dict[str, Any] = {
        "page": page,
        "page_size": page_size,
        "total_records": total_records,
        "total_pages": total_pages,
    }
    if extra_meta:
        meta.update(extra_meta)
    return APIResponse(
        success=True,
        message=message,
        data=data,
        meta=meta,
    )


def error_response(
    message: str,
    errors: list | None = None,
    meta: dict[str, Any] | None = None,
) -> APIResponse[None]:
    return APIResponse(
        success=False,
        message=message,
        data=None,
        meta=meta or {},
        errors=errors or [],
    )
