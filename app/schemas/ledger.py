from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class LedgerResponse(BaseModel):
    id: int
    journal_id: int
    journal_line_id: int
    account_id: int
    posting_date: date
    debit: Decimal
    credit: Decimal
    running_balance: Decimal

    model_config = ConfigDict(from_attributes=True)
