from sqlalchemy.orm import Session

from app.integrations.bizwy.constants import SyncStatus
from app.models.expense_sync import ExpenseSync
from app.repositories.expense_sync_repository import ExpenseSyncRepository


class ExpenseSyncService:
    """Manages expense_sync persistence — no Bizwy or journal logic."""

    def __init__(self, repository: ExpenseSyncRepository) -> None:
        self.repository = repository

    def exists(self, db: Session, expense_id: int) -> bool:
        return self.repository.exists(db, expense_id)

    def get(self, db: Session, expense_id: int) -> ExpenseSync | None:
        return self.repository.get(db, expense_id)

    def is_synced(self, db: Session, expense_id: int) -> bool:
        return self.repository.is_success(db, expense_id)

    def ensure_pending(self, db: Session, expense_id: int) -> ExpenseSync:
        record = self.repository.get(db, expense_id)
        if record is None:
            return self.repository.create_pending(db, expense_id)
        if record.sync_status == SyncStatus.SUCCESS.value:
            return record
        return self.repository.mark_processing(db, expense_id)

    def mark_success(
        self,
        db: Session,
        expense_id: int,
        journal_id: int,
    ) -> ExpenseSync:
        return self.repository.mark_success(db, expense_id, journal_id)

    def mark_failed(
        self,
        db: Session,
        expense_id: int,
        error_message: str,
    ) -> ExpenseSync:
        return self.repository.mark_failed(db, expense_id, error_message)

    def attach_journal(
        self,
        db: Session,
        expense_id: int,
        journal_id: int,
    ) -> ExpenseSync:
        return self.repository.attach_journal(db, expense_id, journal_id)
