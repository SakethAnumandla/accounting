from decimal import Decimal

from pydantic import BaseModel


class ProfitAndLossItem(BaseModel):
    account_code: str
    account_name: str
    amount: Decimal


class ProfitAndLossResponse(BaseModel):
    revenue: list[ProfitAndLossItem]
    expenses: list[ProfitAndLossItem]
    total_revenue: Decimal
    total_expenses: Decimal
    net_profit: Decimal
