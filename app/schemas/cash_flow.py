from decimal import Decimal

from pydantic import BaseModel

from app.core.constants import CashFlowCategory


class CashFlowItem(BaseModel):
    account_code: str
    account_name: str
    amount: Decimal


class CashFlowActivity(BaseModel):
    category: CashFlowCategory
    items: list[CashFlowItem]
    total: Decimal


class CashFlowResponse(BaseModel):
    operating: CashFlowActivity
    investing: CashFlowActivity
    financing: CashFlowActivity
    cash_inflows: Decimal
    cash_outflows: Decimal
    net_cash_flow: Decimal
