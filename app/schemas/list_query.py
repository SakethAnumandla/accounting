from typing import Literal, Optional

from fastapi import Query
from pydantic import BaseModel, Field, field_validator

from app.core.config import settings
from app.performance.pagination import clamp_page_size


class PaginationQuery(BaseModel):
    page: int = Field(default=1, ge=1, description="Page number (1-based).")
    page_size: int = Field(
        default=settings.DEFAULT_PAGE_SIZE,
        ge=1,
        description="Number of records per page.",
    )

    @field_validator("page_size")
    @classmethod
    def validate_page_size(cls, value: int) -> int:
        return clamp_page_size(value)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class SortQuery(BaseModel):
    sort: Optional[str] = Field(
        default=None,
        description="Field name to sort by.",
    )
    order: Literal["asc", "desc"] = Field(
        default="desc",
        description="Sort direction.",
    )


class SearchQuery(BaseModel):
    search: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Free-text search term.",
    )


class ListQueryParams(PaginationQuery, SortQuery, SearchQuery):
    """Combined pagination, sorting, and search parameters."""


def pagination_params(
    page: int = Query(1, ge=1, description="Page number (1-based)."),
    page_size: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="Records per page.",
    ),
) -> PaginationQuery:
    return PaginationQuery(page=page, page_size=page_size)


def sort_params(
    sort: Optional[str] = Query(None, description="Field to sort by."),
    order: Literal["asc", "desc"] = Query("desc", description="Sort direction."),
) -> SortQuery:
    return SortQuery(sort=sort, order=order)


def search_params(
    search: Optional[str] = Query(
        None,
        max_length=200,
        description="Free-text search term.",
    ),
) -> SearchQuery:
    return SearchQuery(search=search)
