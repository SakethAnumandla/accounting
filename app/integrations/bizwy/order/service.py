"""
Order Service

Bizwy order integration only — fetch, validate, and map orders.
Accounting orchestration lives in OrderAccountingIntegrationService.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.integrations.bizwy.events.accounting_event import AccountingEvent
from app.integrations.bizwy.order.client import OrderClient
from app.integrations.bizwy.order.mapper import AccountingOrder, OrderMapper
from app.integrations.bizwy.order.validator import OrderValidator
from app.services.account_mapping_service import AccountMappingService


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

    def close(self) -> None:
        self.client.client.close()
