"""
Order Validator

Validates Bizwy orders before they are processed by the Accounting Engine.
"""

from __future__ import annotations

from app.integrations.bizwy.common.exceptions import ValidationException
from app.integrations.bizwy.order.schemas import BizwyOrder


class OrderValidator:
    """
    Validates order data received from Bizwy.
    """

    VALID_STATUS = {
        "completed",
        "paid",
        "delivered",
        "fulfilled",
        "confirmed",
        "approved",
        "refunded",
        "cp",  # Bizwy business API code (normalized to completed)
    }

    IGNORED_STATUS = {
        "draft",
        "pending",
        "cancelled",
        "canceled",
        "pn",
        "pr",
        "cn",
    }

    def validate(self, order: BizwyOrder) -> None:
        self._validate_status(order)
        self._validate_amount(order)
        self._validate_payment_mode(order)
        self._validate_currency(order)
        self._validate_date(order)

    def _validate_status(self, order: BizwyOrder) -> None:
        status = order.status.lower()
        if status in self.IGNORED_STATUS:
            raise ValidationException(f"Order {order.id} is not postable ({status}).")
        if status not in self.VALID_STATUS and not order.is_refund():
            raise ValidationException(f"Order {order.id} is not completed.")

    def _validate_amount(self, order: BizwyOrder) -> None:
        if order.order_amount <= 0:
            raise ValidationException(
                f"Order {order.id} amount must be greater than zero."
            )

    def _validate_payment_mode(self, order: BizwyOrder) -> None:
        if not order.payment_mode:
            raise ValidationException(f"Order {order.id} has no payment mode.")

    def _validate_currency(self, order: BizwyOrder) -> None:
        if not order.currency_code:
            raise ValidationException(f"Order {order.id} has no currency.")

    def _validate_date(self, order: BizwyOrder) -> None:
        if order.order_date is None:
            raise ValidationException(f"Order {order.id} has no order date.")

    def validate_many(self, orders: list[BizwyOrder]) -> list[BizwyOrder]:
        valid_orders = []
        for order in orders:
            try:
                self.validate(order)
                valid_orders.append(order)
            except ValidationException:
                continue
        return valid_orders
