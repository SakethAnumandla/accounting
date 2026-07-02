"""
Bizwy Expense Schemas

These schemas represent the exact payload returned
by the Bizwy Expense APIs.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ApprovalChain(BaseModel):
    level: int
    role: str
    label: str
    approver: Optional[str] = None
    status: str
    comments: Optional[str] = None


class ApprovalProgress(BaseModel):
    key: str
    label: str
    state: str


class ExpenseFile(BaseModel):
    file_url: Optional[str] = None
    preview_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    can_preview: bool = False


class BizwyExpense(BaseModel):
    """
    Represents one Expense returned
    from the Bizwy Expense API.
    """

    model_config = ConfigDict(extra="ignore")

    id: int

    user_id: int

    expense_number: Optional[str] = None

    expense_name: Optional[str] = None

    expense_amount: float

    expense_date: datetime

    bill_name: Optional[str] = None

    bill_number: Optional[str] = None

    bill_amount: float

    bill_date: datetime

    description: Optional[str] = None

    vendor_name: Optional[str] = None

    payment_mode: Optional[str] = None

    payment_method: Optional[str] = None

    status: str

    approval_status: Optional[str] = None

    upload_method: Optional[str] = None

    financial_year: Optional[str] = None

    currency_code: Optional[str] = None

    country_code: Optional[str] = None

    main_category: Optional[str] = None

    sub_category: Optional[str] = None

    manual_category: Optional[str] = None

    line_item: Optional[str] = None

    line_item_label: Optional[str] = None

    tax_amount: float = 0

    gst_amount: Optional[float] = None

    gst_rate_pct: Optional[float] = None

    amount_excl_gst: Optional[float] = None

    subtotal: Optional[float] = None

    discount_amount: float = 0

    itc_eligible: bool = False

    hashtags: list[str] = []

    recommended_hashtags: list[str] = []

    files: list = []

    file_url: Optional[str] = None

    preview_url: Optional[str] = None

    thumbnail_url: Optional[str] = None

    file_name: Optional[str] = None

    file_size: Optional[int] = None

    mime_type: Optional[str] = None

    can_preview: bool = False

    is_duplicate: bool = False

    is_editable: bool = False

    approval_chain: list[ApprovalChain] = []

    approval_progress: list[ApprovalProgress] = []

    approval_remarks: list = []

    rejection_reason: Optional[str] = None

    claim_id: Optional[int] = None

    submitted_by_name: Optional[str] = None

    submitted_by_role: Optional[str] = None

    submitted_by_display: Optional[str] = None

    created_at: datetime

    updated_at: Optional[datetime] = None

    approved_at: Optional[datetime] = None


ExpenseList = list[BizwyExpense]
