"""
Bizwy Order Schemas

These schemas represent the payload returned
by the Bizwy Order APIs.
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BizwyOrder(BaseModel):
    """
    Represents one Order returned from the Bizwy Order API.
    """

    model_config = ConfigDict(extra="ignore")

    id: int

    user_id: int | None = None

    order_number: Optional[str] = None

    order_amount: float = Field(default=0)

    order_date: datetime | None = None

    customer_name: Optional[str] = None

    payment_mode: Optional[str] = None

    payment_method: Optional[str] = None

    status: str

    currency_code: Optional[str] = None

    tax_amount: float = 0

    gst_amount: Optional[float] = None

    gst_rate_pct: Optional[float] = None

    amount_excl_gst: Optional[float] = None

    subtotal: Optional[float] = None

    discount_amount: float = 0

    transaction_type: Optional[str] = None

    order_type: Optional[str] = None

    description: Optional[str] = None

    financial_year: Optional[str] = None

    created_at: datetime | None = None

    updated_at: Optional[datetime] = None

    @model_validator(mode="before")
    @classmethod
    def normalize_fields(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if not data.get("order_amount"):
            for key in ("total_amount", "bill_amount", "grand_total", "amount"):
                if data.get(key):
                    data["order_amount"] = data[key]
                    break

        if not data.get("order_date"):
            for key in ("created_at", "bill_date", "transaction_date"):
                if data.get(key):
                    data["order_date"] = data[key]
                    break

        if not data.get("payment_mode") and data.get("payment_method"):
            data["payment_mode"] = data["payment_method"]

        return data

    def is_refund(self) -> bool:
        indicators = (
            self.transaction_type,
            self.order_type,
            self.status,
        )
        for value in indicators:
            if value and value.lower() in {"refund", "refunded", "return", "returned"}:
                return True
        return False


OrderList = list[BizwyOrder]
