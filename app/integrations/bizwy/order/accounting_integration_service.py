"""
Order Accounting Integration Service

Bridge between Bizwy order integration and the Accounting Engine.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.integrations.bizwy.common.exceptions import ValidationException
from app.integrations.bizwy.order.schemas import BizwyOrder
from app.integrations.bizwy.order.service import OrderService
from app.integrations.bizwy.order.sync_result import SyncOrderOutcome
from app.services.journal_posting_service import JournalPostingService
from app.services.journal_service import JournalService
from app.services.order_sync_service import OrderSyncService


class OrderAccountingIntegrationService:
    """Orchestrates Bizwy order sync into journals and the general ledger."""

    def __init__(
        self,
        order_service: OrderService,
        journal_service: JournalService,
        journal_posting_service: JournalPostingService,
        order_sync_service: OrderSyncService,
    ) -> None:
        self.order_service = order_service
        self.journal_service = journal_service
        self.journal_posting_service = journal_posting_service
        self.order_sync_service = order_sync_service

    def sync_order(
        self,
        db: Session,
        order: BizwyOrder,
    ) -> SyncOrderOutcome:
        if self.order_sync_service.is_synced(db, order.id):
            return SyncOrderOutcome.SKIPPED

        try:
            self.order_service.validator.validate(order)
        except ValidationException:
            return SyncOrderOutcome.SKIPPED

        record = self.order_sync_service.ensure_pending(db, order.id)
        journal_id: int | None = record.journal_id

        try:
            if journal_id is None:
                event = self.order_service.mapper.to_accounting_event(db, order)
                result = self.journal_service.create_from_accounting_event(
                    db,
                    event,
                )
                if result.data is None:
                    raise ValidationException(
                        f"Failed to create journal for order {order.id}."
                    )
                journal_id = result.data.id
                self.order_sync_service.attach_journal(db, order.id, journal_id)

            post_result = self.journal_posting_service.post(db, journal_id)
            if post_result.data is None:
                raise ValidationException(
                    f"Failed to post journal for order {order.id}."
                )

            self.order_sync_service.mark_success(db, order.id, journal_id)
            db.commit()
            return SyncOrderOutcome.SUCCESS

        except Exception as exc:
            db.rollback()
            self.order_sync_service.ensure_pending(db, order.id)
            if journal_id is not None:
                self.order_sync_service.attach_journal(db, order.id, journal_id)
            self.order_sync_service.mark_failed(db, order.id, str(exc))
            db.commit()
            return SyncOrderOutcome.FAILED

    def close(self) -> None:
        self.order_service.close()
