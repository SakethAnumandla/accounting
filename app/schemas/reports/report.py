from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

from app.utils.pagination import PaginatedResult


class ReportMeta(BaseModel):
    report_name: str
    report_type: str
    period: str
    generated_at: str
    filters: dict[str, Any] = Field(default_factory=dict)


class BalanceSummary(BaseModel):
    total_debit: Decimal = Decimal("0.00")
    total_credit: Decimal = Decimal("0.00")
    balance: Decimal = Decimal("0.00")


class JournalReportData(BaseModel):
    opening_balance: BalanceSummary
    transactions: PaginatedResult[Any]
    closing_balance: BalanceSummary


class LedgerReportData(BaseModel):
    opening_balance: BalanceSummary
    transactions: PaginatedResult[Any]
    closing_balance: BalanceSummary
    account_id: int | None = None
    account_ids: list[int] = Field(default_factory=list)


class TrialBalanceReportData(BaseModel):
    items: list[Any]
    total_debit: Decimal
    total_credit: Decimal
    is_balanced: bool


class ProfitLossReportData(BaseModel):
    revenue: list[Any]
    cogs: list[Any]
    operating_expenses: list[Any]
    total_revenue: Decimal
    total_cogs: Decimal
    gross_profit: Decimal
    total_operating_expenses: Decimal
    net_profit: Decimal
    period: str


class BalanceSheetReportData(BaseModel):
    assets: list[Any]
    liabilities: list[Any]
    equity: list[Any]
    total_assets: Decimal
    total_liabilities: Decimal
    total_equity: Decimal
    total_liabilities_and_equity: Decimal
    is_balanced: bool
    as_of_date: date | None = None
    current_year_earnings: Decimal = Decimal("0.00")


class CashFlowReportData(BaseModel):
    operating: dict[str, Any]
    investing: dict[str, Any]
    financing: dict[str, Any]
    opening_cash: Decimal
    closing_cash: Decimal
    net_cash_flow: Decimal
    period: str


class ReportResult(BaseModel):
    meta: ReportMeta
    data: Any


class ReportResponse(BaseModel):
    report_name: str
    data: Any
