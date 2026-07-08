from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class BalanceSheetItem(BaseModel):
    account_code: str
    account_name: str
    amount: Decimal


class BalanceSheetResponse(BaseModel):
    assets: list[BalanceSheetItem]
    liabilities: list[BalanceSheetItem]
    equity: list[BalanceSheetItem]
    total_assets: Decimal
    total_liabilities: Decimal
    total_equity: Decimal
    total_liabilities_and_equity: Decimal
    as_of_date: date | None = None
    is_balanced: bool = True
    current_year_earnings: Decimal = Decimal("0.00")
