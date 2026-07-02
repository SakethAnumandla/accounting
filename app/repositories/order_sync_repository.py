from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.integrations.bizwy.constants import SyncStatus
from app.models.order_sync import OrderSync
from app.repositories.base_repository import BaseRepository


class OrderSyncRepository(BaseRepository[OrderSync]):

    def __init__(self) -> None:
        super().__init__(OrderSync)

    def exists(self, db: Session, order_id: int) -> bool:
        return self.get(db, order_id=order_id) is not None

    def get(self, db: Session, order_id: int) -> OrderSync | None:
        return super().get(db, order_id=order_id)

    def get_by_order_id(self, db: Session, order_id: int) -> OrderSync | None:
        return self.get(db, order_id)

    def is_success(self, db: Session, order_id: int) -> bool:
        record = self.get(db, order_id)
        return record is not None and record.sync_status == SyncStatus.SUCCESS.value

    def create_pending(self, db: Session, order_id: int) -> OrderSync:
        return self.create(
            db,
            OrderSync(
                order_id=order_id,
                journal_id=None,
                sync_status=SyncStatus.PENDING.value,
                retry_count=0,
            ),
        )

    def mark_success(
        self,
        db: Session,
        order_id: int,
        journal_id: int,
    ) -> OrderSync:
        record = self._get_or_raise(db, order_id)
        record.journal_id = journal_id
        record.sync_status = SyncStatus.SUCCESS.value
        record.synced_at = datetime.now(timezone.utc)
        record.error_message = None
        return self.update(db, record)

    def mark_failed(
        self,
        db: Session,
        order_id: int,
        error_message: str,
    ) -> OrderSync:
        record = self._get_or_raise(db, order_id)
        record.sync_status = SyncStatus.FAILED.value
        record.retry_count += 1
        record.error_message = error_message
        return self.update(db, record)

    def mark_processing(self, db: Session, order_id: int) -> OrderSync:
        record = self.get(db, order_id)
        if record is None:
            return self.create_pending(db, order_id)
        record.sync_status = SyncStatus.PROCESSING.value
        record.error_message = None
        return self.update(db, record)

    def attach_journal(
        self,
        db: Session,
        order_id: int,
        journal_id: int,
    ) -> OrderSync:
        record = self._get_or_raise(db, order_id)
        record.journal_id = journal_id
        return self.update(db, record)

    def _get_or_raise(self, db: Session, order_id: int) -> OrderSync:
        record = self.get(db, order_id)
        if record is None:
            raise ValueError(f"Order sync record not found for order {order_id}.")
        return record
