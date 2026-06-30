import math
from typing import Any, Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Query as SQLAlchemyQuery

T = TypeVar("T")


class PaginationParams:
    def __init__(
        self,
        page: int = Query(1, ge=1, description="Page number (1-based)."),
        page_size: int = Query(20, ge=1, le=100, description="Items per page."),
    ) -> None:
        self.page = page
        self.page_size = page_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


class PaginatedResult(BaseModel, Generic[T]):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


def paginate(
    items: list[T],
    total: int,
    params: PaginationParams,
) -> PaginatedResult[T]:
    total_pages = math.ceil(total / params.page_size) if total else 0
    return PaginatedResult(
        items=items,
        total=total,
        page=params.page,
        page_size=params.page_size,
        total_pages=total_pages,
    )


def paginate_query(
    query: SQLAlchemyQuery,
    params: PaginationParams,
) -> PaginatedResult[Any]:
    total = query.count()
    items = (
        query.offset(params.offset)
        .limit(params.limit)
        .all()
    )
    return paginate(items, total, params)
