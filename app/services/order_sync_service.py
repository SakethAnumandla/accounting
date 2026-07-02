from sqlalchemy.orm import Session

from app.integrations.bizwy.constants import SyncStatus
from app.models.order_sync import OrderSync
from app.repositories.order_sync_repository import OrderSyncRepository


class OrderSyncService:
    """Manages order_sync persistence — no Bizwy or journal logic."""

    def __init__(self, repository: OrderSyncRepository) -> None:
        self.repository = repository

    def exists(self, db: Session, order_id: int) -> bool:
        return self.repository.exists(db, order_id)

    def get(self, db: Session, order_id: int) -> OrderSync | None:
        return self.repository.get(db, order_id)

    def is_synced(self, db: Session, order_id: int) -> bool:
        return self.repository.is_success(db, order_id)

    def ensure_pending(self, db: Session, order_id: int) -> OrderSync:
        record = self.repository.get(db, order_id)
        if record is None:
            return self.repository.create_pending(db, order_id)
        if record.sync_status == SyncStatus.SUCCESS.value:
            return record
        return self.repository.mark_processing(db, order_id)

    def mark_success(
        self,
        db: Session,
        order_id: int,
        journal_id: int,
    ) -> OrderSync:
        return self.repository.mark_success(db, order_id, journal_id)

    def mark_failed(
        self,
        db: Session,
        order_id: int,
        error_message: str,
    ) -> OrderSync:
        return self.repository.mark_failed(db, order_id, error_message)

    def attach_journal(
        self,
        db: Session,
        order_id: int,
        journal_id: int,
    ) -> OrderSync:
        return self.repository.attach_journal(db, order_id, journal_id)
