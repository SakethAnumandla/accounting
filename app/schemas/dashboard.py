from decimal import Decimal

from pydantic import BaseModel


class DashboardResponse(BaseModel):
    total_accounts: int
    total_journal_entries: int
    total_posted_journals: int
    total_draft_journals: int
    pending_journals: int
    today_journals: int
    monthly_journals: int
    yearly_journals: int
    monthly_revenue: Decimal
    monthly_expenses: Decimal
    yearly_revenue: Decimal
    yearly_expenses: Decimal
    total_debit: Decimal
    total_credit: Decimal
    cash_balance: Decimal
    net_profit: Decimal
