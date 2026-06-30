from pydantic import BaseModel, ConfigDict
from typing import Optional

from app.core.constants import (
    AccountStatus,
    AccountType,
    CashFlowCategory,
    NormalBalance,
)


class ChartOfAccountCreate(BaseModel):
    account_code: str
    account_name: str
    description: Optional[str] = None
    account_type: AccountType
    normal_balance: NormalBalance
    parent_account_id: Optional[int] = None
    level: int = 1
    allow_posting: bool = True
    is_active: bool = True
    is_system: bool = False
    status: AccountStatus = AccountStatus.ACTIVE
    cash_flow_category: CashFlowCategory = CashFlowCategory.OPERATING


class ChartOfAccountUpdate(BaseModel):
    account_name: Optional[str] = None
    description: Optional[str] = None
    account_type: Optional[AccountType] = None
    normal_balance: Optional[NormalBalance] = None
    parent_account_id: Optional[int] = None
    level: Optional[int] = None
    allow_posting: Optional[bool] = None
    is_active: Optional[bool] = None
    is_system: Optional[bool] = None
    status: Optional[AccountStatus] = None
    cash_flow_category: Optional[CashFlowCategory] = None


class ChartOfAccountResponse(BaseModel):
    id: int
    account_code: str
    account_name: str
    description: Optional[str]
    account_type: AccountType
    normal_balance: NormalBalance
    parent_account_id: Optional[int]
    level: int
    allow_posting: bool
    is_active: bool
    is_system: bool
    status: AccountStatus
    cash_flow_category: CashFlowCategory

    model_config = ConfigDict(from_attributes=True)
