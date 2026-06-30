from datetime import date, timedelta
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

from app.core.constants import AccountType, EntryType, JournalStatus
from app.exceptions import InvalidDateRangeException


class PeriodPreset(str, Enum):
    CURRENT_MONTH = "current_month"
    PREVIOUS_MONTH = "previous_month"
    CURRENT_YEAR = "current_year"
    CUSTOM = "custom"


class UniversalReportFilter(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    as_of_date: Optional[date] = None
    fiscal_year_id: Optional[int] = None
    accounting_period_id: Optional[int] = None
    account_id: Optional[int] = None
    account_ids: Optional[str] = Field(
        default=None,
        description="Comma-separated account IDs for multi-account ledger reports.",
    )
    journal_status: Optional[JournalStatus] = None
    account_type: Optional[AccountType] = None
    entry_type: Optional[EntryType] = None
    journal_number: Optional[str] = None
    reference_number: Optional[str] = None
    narration: Optional[str] = None
    search: Optional[str] = Field(default=None, max_length=200)
    period_preset: Optional[PeriodPreset] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=1000)
    sort: Optional[str] = None
    order: Literal["asc", "desc"] = "desc"
    stream: bool = False

    @model_validator(mode="after")
    def validate_range(self) -> "UniversalReportFilter":
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise InvalidDateRangeException()
        return self

    def parsed_account_ids(self) -> list[int]:
        if not self.account_ids:
            return []
        return [int(x.strip()) for x in self.account_ids.split(",") if x.strip()]

    def apply_period_preset(self) -> "UniversalReportFilter":
        if not self.period_preset or self.period_preset == PeriodPreset.CUSTOM:
            return self

        today = date.today()
        data = self.model_copy()

        if self.period_preset == PeriodPreset.CURRENT_MONTH:
            data.start_date = today.replace(day=1)
            data.end_date = today
        elif self.period_preset == PeriodPreset.PREVIOUS_MONTH:
            first_of_month = today.replace(day=1)
            last_month_end = first_of_month - timedelta(days=1)
            data.start_date = last_month_end.replace(day=1)
            data.end_date = last_month_end
        elif self.period_preset == PeriodPreset.CURRENT_YEAR:
            data.start_date = today.replace(month=1, day=1)
            data.end_date = today

        return data


def resolve_filter_dates(
    filters: UniversalReportFilter,
    *,
    fiscal_year_start: date | None = None,
    fiscal_year_end: date | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
) -> UniversalReportFilter:
    """Merge fiscal year / period bounds into filter date range."""
    resolved = filters.apply_period_preset()
    start = resolved.start_date
    end = resolved.end_date or resolved.as_of_date

    if fiscal_year_start:
        start = max(start, fiscal_year_start) if start else fiscal_year_start
    if fiscal_year_end:
        end = min(end, fiscal_year_end) if end else fiscal_year_end
    if period_start:
        start = max(start, period_start) if start else period_start
    if period_end:
        end = min(end, period_end) if end else period_end

    return resolved.model_copy(update={"start_date": start, "end_date": end})
