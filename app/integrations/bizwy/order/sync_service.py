"""
Order Synchronization Engine

Coordinates batch sync from Bizwy into the accounting engine
with duplicate protection, retries, and summary reporting.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.integrations.bizwy.order.accounting_integration_service import (
    OrderAccountingIntegrationService,
)
from app.integrations.bizwy.order.service import OrderService
from app.integrations.bizwy.order.sync_result import OrderSyncResult, SyncOrderOutcome


class OrderSynchronizationService:
    """Bizwy order synchronization orchestrator."""

    def __init__(
        self,
        order_service: OrderService,
        integration_service: OrderAccountingIntegrationService,
    ) -> None:
        self.order_service = order_service
        self.integration_service = integration_service

    def sync_all(self, db: Session) -> OrderSyncResult:
        orders = self.order_service.client.get_orders()
        result = OrderSyncResult(total=len(orders))

        for order in orders:
            outcome = self.integration_service.sync_order(db, order)
            if outcome == SyncOrderOutcome.SKIPPED:
                result.skipped += 1
            elif outcome == SyncOrderOutcome.SUCCESS:
                result.processed += 1
            elif outcome == SyncOrderOutcome.FAILED:
                result.failed += 1
                record = self.integration_service.order_sync_service.get(
                    db,
                    order.id,
                )
                if record and record.error_message:
                    result.errors.append(
                        f"Order {order.id}: {record.error_message}"
                    )

        return result

    def close(self) -> None:
        self.integration_service.close()
