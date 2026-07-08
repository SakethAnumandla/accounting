from datetime import date
from typing import Literal, Optional

from fastapi import Query
from pydantic import BaseModel, Field, model_validator

from app.core.constants import AccountStatus, AccountType, EntryType, JournalStatus
from app.exceptions import InvalidDateRangeException
from app.core.config import settings
from app.performance.pagination import clamp_page_size
from app.schemas.list_query import ListQueryParams


class DateRangeFilter(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None

    @model_validator(mode="after")
    def validate_range(self) -> "DateRangeFilter":
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise InvalidDateRangeException()
        return self


class ChartOfAccountListFilter(ListQueryParams):
    account_type: Optional[AccountType] = None
    status: Optional[AccountStatus] = None
    is_active: Optional[bool] = None


class JournalListFilter(ListQueryParams, DateRangeFilter):
    status: Optional[JournalStatus] = None
    entry_type: Optional[EntryType] = None
    reference_number: Optional[str] = None
    source_type: Optional[str] = None
    source_id: Optional[str] = None
    journal_number: Optional[str] = None
    journal_date: Optional[date] = None


class AttachmentListFilter(ListQueryParams, DateRangeFilter):
    journal_id: Optional[int] = None
    mime_type: Optional[str] = None
    extension: Optional[str] = None
    min_size: Optional[int] = Field(default=None, ge=0)
    max_size: Optional[int] = Field(default=None, ge=0)
    filename: Optional[str] = None


class LedgerFilter(DateRangeFilter, ListQueryParams):
    pass


class ReportFilter(DateRangeFilter):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=settings.DEFAULT_PAGE_SIZE, ge=1)
    report_type: Optional[str] = None
    fiscal_year_id: Optional[int] = None
    accounting_period_id: Optional[int] = None
    account_id: Optional[int] = None


def chart_of_account_filter_params(
    page: int = Query(1, ge=1),
    page_size: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
    ),
    sort: Optional[str] = Query(None),
    order: Literal["asc", "desc"] = Query("desc"),
    search: Optional[str] = Query(None, max_length=200),
    account_type: Optional[AccountType] = Query(None),
    status: Optional[AccountStatus] = Query(None),
    is_active: Optional[bool] = Query(None),
) -> ChartOfAccountListFilter:
    return ChartOfAccountListFilter(
        page=page,
        page_size=page_size,
        sort=sort,
        order=order,
        search=search,
        account_type=account_type,
        status=status,
        is_active=is_active,
    )


def journal_filter_params(
    page: int = Query(1, ge=1),
    page_size: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
    ),
    sort: Optional[str] = Query(None),
    order: Literal["asc", "desc"] = Query("desc"),
    search: Optional[str] = Query(None, max_length=200),
    status: Optional[JournalStatus] = Query(None),
    entry_type: Optional[EntryType] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    journal_date: Optional[date] = Query(None),
    reference_number: Optional[str] = Query(None),
    source_type: Optional[str] = Query(None),
    source_id: Optional[str] = Query(None),
    journal_number: Optional[str] = Query(None),
) -> JournalListFilter:
    return JournalListFilter(
        page=page,
        page_size=page_size,
        sort=sort,
        order=order,
        search=search,
        status=status,
        entry_type=entry_type,
        start_date=start_date,
        end_date=end_date,
        journal_date=journal_date,
        reference_number=reference_number,
        source_type=source_type,
        source_id=source_id,
        journal_number=journal_number,
    )


def attachment_filter_params(
    page: int = Query(1, ge=1),
    page_size: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
    ),
    sort: Optional[str] = Query(None),
    order: Literal["asc", "desc"] = Query("desc"),
    search: Optional[str] = Query(None, max_length=200),
    journal_id: Optional[int] = Query(None),
    mime_type: Optional[str] = Query(None),
    extension: Optional[str] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    min_size: Optional[int] = Query(None, ge=0),
    max_size: Optional[int] = Query(None, ge=0),
    filename: Optional[str] = Query(None),
) -> AttachmentListFilter:
    return AttachmentListFilter(
        page=page,
        page_size=page_size,
        sort=sort,
        order=order,
        search=search,
        journal_id=journal_id,
        mime_type=mime_type,
        extension=extension,
        start_date=start_date,
        end_date=end_date,
        min_size=min_size,
        max_size=max_size,
        filename=filename,
    )


def ledger_filter_params(
    page: int = Query(1, ge=1),
    page_size: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
    ),
    sort: Optional[str] = Query(None),
    order: Literal["asc", "desc"] = Query("desc"),
    search: Optional[str] = Query(None, max_length=200),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
) -> LedgerFilter:
    return LedgerFilter(
        page=page,
        page_size=page_size,
        sort=sort,
        order=order,
        search=search,
        start_date=start_date,
        end_date=end_date,
    )


def date_range_filter_params(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
) -> DateRangeFilter:
    return DateRangeFilter(start_date=start_date, end_date=end_date)

