from decimal import Decimal

from pydantic import BaseModel


class TrialBalanceResponse(BaseModel):
    account_id: int
    account_code: str
    account_name: str
    total_debit: Decimal
    total_credit: Decimal
