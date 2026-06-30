from datetime import date, datetime
from typing import Literal, Optional

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.config import settings
from app.performance.pagination import clamp_page_size


class AuditLogFilter(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    module: Optional[str] = None
    entity: Optional[str] = None
    record_id: Optional[int] = None
    action: Optional[str] = None
    request_id: Optional[str] = None
    user_id: Optional[int] = None
    search: Optional[str] = Field(default=None, max_length=200)
    sort: Optional[str] = None
    order: Literal["asc", "desc"] = "desc"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=settings.DEFAULT_PAGE_SIZE, ge=1)

    @field_validator("page_size")
    @classmethod
    def _clamp_page_size(cls, value: int) -> int:
        return clamp_page_size(value)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def audit_log_query_params(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    record_id: Optional[int] = Query(None),
    request_id: Optional[str] = Query(None),
    user_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None, max_length=200),
    sort: Optional[str] = Query(None),
    order: Literal["asc", "desc"] = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
    ),
) -> AuditLogFilter:
    return AuditLogFilter(
        start_date=start_date,
        end_date=end_date,
        record_id=record_id,
        request_id=request_id,
        user_id=user_id,
        search=search,
        sort=sort,
        order=order,
        page=page,
        page_size=page_size,
    )


def audit_log_filter_params(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    module: Optional[str] = Query(None),
    entity: Optional[str] = Query(None),
    record_id: Optional[int] = Query(None),
    action: Optional[str] = Query(None),
    request_id: Optional[str] = Query(None),
    user_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None, max_length=200),
    sort: Optional[str] = Query(None),
    order: Literal["asc", "desc"] = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
    ),
) -> AuditLogFilter:
    return AuditLogFilter(
        start_date=start_date,
        end_date=end_date,
        module=module,
        entity=entity,
        record_id=record_id,
        action=action,
        request_id=request_id,
        user_id=user_id,
        search=search,
        sort=sort,
        order=order,
        page=page,
        page_size=page_size,
    )


class AuditLogResponse(BaseModel):
    id: int
    module: str
    entity: str
    record_id: int
    action: str
    description: str
    old_values: dict | None = None
    new_values: dict | None = None
    user_id: int | None = None
    request_id: str | None = None
    ip_address: str | None = None
    integrity_hash: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
