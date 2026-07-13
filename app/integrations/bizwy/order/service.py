"""
Order Service

Bizwy order integration — fetch, create (local/manual), validate, and map orders.
Accounting orchestration lives in OrderAccountingIntegrationService.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.integrations.bizwy.events.accounting_event import AccountingEvent
from app.integrations.bizwy.order.client import OrderClient
from app.integrations.bizwy.order.mapper import AccountingOrder, OrderMapper
from app.integrations.bizwy.order.schemas import BizwyOrder
from app.integrations.bizwy.order.validator import OrderValidator
from app.services.account_mapping_service import AccountMappingService


def _generate_order_id() -> int:
    """Bizwy-style order id: YYMMDD + time-based suffix."""
    now = datetime.now(timezone.utc)
    suffix = int(now.timestamp() * 1000) % 100_000
    return int(f"{now:%y%m%d}{suffix:05d}")


class OrderService:
    """Handles Bizwy order API integration workflow."""

    def __init__(
        self,
        mapping_service: AccountMappingService | None = None,
        client: OrderClient | None = None,
        validator: OrderValidator | None = None,
        mapper: OrderMapper | None = None,
    ) -> None:
        self.client = client or OrderClient()
        self.validator = validator or OrderValidator()
        self.mapper = mapper or OrderMapper(mapping_service=mapping_service)

    def get_accounting_orders(self) -> list[AccountingOrder]:
        orders = self.client.get_orders()
        valid_orders = self.validator.validate_many(orders)
        return [self.mapper.to_accounting(order) for order in valid_orders]

    def get_accounting_events(self, db: Session) -> list[AccountingEvent]:
        orders = self.client.get_orders()
        valid_orders = self.validator.validate_many(orders)
        return [
            self.mapper.to_accounting_event(db, order)
            for order in valid_orders
        ]

    def build_manual_order(
        self,
        payload: dict[str, Any],
        *,
        user_id: int,
        company_id: int,
    ) -> BizwyOrder:
        """
        Build a completed order from manual payload (expense-style, no auth).

        Bizwy placeOrder.php requires a POS session, so manual create builds
        the order locally and posts it through the accounting sync path.
        """
        order_id = int(payload.get("order_id") or _generate_order_id())
        first = (payload.get("first_name") or "").strip()
        last = (payload.get("last_name") or "").strip()
        customer_name = f"{first} {last}".strip() or f"Customer {user_id}"
        net = float(payload.get("net_amount") or 0)
        total = float(payload.get("total_amount") or 0)
        discount = float(payload.get("discount_amount") or 0)
        tax = max(total - net, 0.0) if net and total else 0.0
        now = datetime.now(timezone.utc)

        raw = {
            "id": order_id,
            "order_id": str(order_id),
            "order_number": str(order_id),
            "user_id": user_id,
            "company_id": company_id,
            "customer_id": payload.get("customer_id", user_id),
            "executive_id": payload.get("executive_id", user_id),
            "customer_mobile": payload.get("customer_mobile") or "",
            "first_name": first,
            "last_name": last,
            "customer_name": customer_name,
            "net_amount": net,
            "total_amount": total,
            "order_amount": total,
            "discount_amount": discount,
            "tax_amount": tax,
            "gst_amount": tax,
            "amount_excl_gst": net if net else total,
            "order_payment_type": payload.get("order_payment_type") or "CASH",
            "payment_mode": str(
                payload.get("order_payment_type") or "CASH"
            ).strip().lower(),
            "order_status": payload.get("order_status") or "CP",
            "status": "completed",
            "order_type": payload.get("order_type") or "Order",
            "currency_code": "INR",
            "order_date": now,
            "creat_dtm": now.isoformat(sep=" ", timespec="seconds"),
            "description": f"Sales Order {order_id}",
        }
        return BizwyOrder.model_validate(raw)

    def close(self) -> None:
        self.client.close()
