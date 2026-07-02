"""
Bizwy Order Client

Responsible only for communicating with Bizwy Order APIs.
NO accounting logic should exist here.
"""

from __future__ import annotations

from app.integrations.bizwy.common.client import BizwyClient
from app.integrations.bizwy.constants import ORDER_ENDPOINT
from app.integrations.bizwy.order.schemas import BizwyOrder, OrderList


class OrderClient:

    def __init__(self) -> None:
        self.client = BizwyClient()

    def get_orders(self) -> OrderList:
        response = self.client.get(ORDER_ENDPOINT)
        if isinstance(response, dict):
            items = response.get("data") or response.get("orders") or []
        else:
            items = response
        return [BizwyOrder.model_validate(order) for order in items]

    def get_order(self, order_id: int) -> BizwyOrder:
        response = self.client.get(f"{ORDER_ENDPOINT}/{order_id}")
        if isinstance(response, dict) and "data" in response:
            return BizwyOrder.model_validate(response["data"])
        return BizwyOrder.model_validate(response)
