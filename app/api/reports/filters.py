from datetime import date
from typing import Literal, Optional

from fastapi import Query

from app.core.constants import AccountType, EntryType, JournalStatus
from app.reports.filters import PeriodPreset, UniversalReportFilter


def report_filter_params(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    as_of_date: Optional[date] = Query(None),
    fiscal_year_id: Optional[int] = Query(None),
    accounting_period_id: Optional[int] = Query(None),
    account_id: Optional[int] = Query(None),
    account_ids: Optional[str] = Query(
        None,
        description="Comma-separated account IDs for multi-account ledger reports.",
    ),
    journal_status: Optional[JournalStatus] = Query(None),
    account_type: Optional[AccountType] = Query(None),
    entry_type: Optional[EntryType] = Query(None),
    journal_number: Optional[str] = Query(None),
    reference_number: Optional[str] = Query(None),
    narration: Optional[str] = Query(None),
    search: Optional[str] = Query(None, max_length=200),
    period_preset: Optional[PeriodPreset] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=1000),
    sort: Optional[str] = Query(None),
    order: Literal["asc", "desc"] = Query("desc"),
    stream: bool = Query(False),
) -> UniversalReportFilter:
    return UniversalReportFilter(
        start_date=start_date,
        end_date=end_date,
        as_of_date=as_of_date,
        fiscal_year_id=fiscal_year_id,
        accounting_period_id=accounting_period_id,
        account_id=account_id,
        account_ids=account_ids,
        journal_status=journal_status,
        account_type=account_type,
        entry_type=entry_type,
        journal_number=journal_number,
        reference_number=reference_number,
        narration=narration,
        search=search,
        period_preset=period_preset,
        page=page,
        page_size=page_size,
        sort=sort,
        order=order,
        stream=stream,
    )
