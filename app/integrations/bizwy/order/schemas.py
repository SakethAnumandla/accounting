"""
Bizwy Order Schemas

Supports both the business.bizwy.in order history API and the future
api.bizwy.in/orders REST format.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

PAYMENT_MODE_MAP = {
    "CASH": "cash",
    "UPI": "upi",
    "CARD": "card",
    "BANK": "bank",
    "NETBANKING": "bank",
    "NET_BANKING": "bank",
    "WALLET": "wallet",
    "BHIM": "upi",
    "GPAY": "upi",
    "GOOGLEPAY": "upi",
    "GOOGLE_PAY": "upi",
    "PAYTM": "upi",
    "PHONEPE": "upi",
    "DUES": "dues",
    "DUE": "dues",
    "CREDIT": "dues",
    "ON_CREDIT": "dues",
    "CREDIT_SALE": "dues",
    "CREDIT_SALES": "dues",
}

STATUS_MAP = {
    "CP": "completed",
    "PN": "pending",
    "PR": "processing",
    "CN": "cancelled",
    "RF": "refunded",
}


class BizwyOrder(BaseModel):
    """Represents one order from Bizwy order APIs."""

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

        # business.bizwy.in: order_id (string) -> id (int)
        if not data.get("id") and data.get("order_id") is not None:
            raw_id = str(data["order_id"]).lstrip("0") or "0"
            data["id"] = int(raw_id)

        if not data.get("order_number") and data.get("order_id") is not None:
            data["order_number"] = str(data["order_id"])

        # Amount: prefer total_amount (business API), then other aliases
        if not data.get("order_amount"):
            for key in ("total_amount", "bill_amount", "grand_total", "amount"):
                if data.get(key) not in (None, ""):
                    data["order_amount"] = float(data[key])
                    break

        # Net / tax split from business API fields
        net = data.get("net_amount")
        total = data.get("total_amount") or data.get("order_amount")
        if net not in (None, "") and total not in (None, ""):
            try:
                tax = float(total) - float(net)
                if tax > 0:
                    data.setdefault("tax_amount", tax)
                    data.setdefault("gst_amount", tax)
                    data.setdefault("amount_excl_gst", float(net))
            except (TypeError, ValueError):
                pass

        # Date aliases
        if not data.get("order_date"):
            for key in ("created_at", "creat_dtm", "bill_date", "transaction_date"):
                if data.get(key):
                    data["order_date"] = data[key]
                    break

        # Status: business API order_status code -> normalized status
        if data.get("order_status") and not data.get("status"):
            code = str(data["order_status"]).upper()
            data["status"] = STATUS_MAP.get(code, code.lower())

        # Payment mode: business API order_payment_type
        if not data.get("payment_mode"):
            raw_payment = data.get("order_payment_type") or data.get("payment_method")
            if isinstance(raw_payment, list):
                raw_payment = raw_payment[0] if raw_payment else None
            if raw_payment:
                key = str(raw_payment).strip().upper()
                normalized = PAYMENT_MODE_MAP.get(
                    key,
                    str(raw_payment).strip().lower(),
                )
                data["payment_mode"] = normalized

        # Customer name from first/last name
        if not data.get("customer_name"):
            first = (data.get("first_name") or "").strip()
            last = (data.get("last_name") or "").strip()
            full = f"{first} {last}".strip()
            if full:
                data["customer_name"] = full

        if not data.get("currency_code"):
            data["currency_code"] = "INR"

        if not data.get("description") and data.get("order_number"):
            data["description"] = f"Sales Order {data['order_number']}"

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
