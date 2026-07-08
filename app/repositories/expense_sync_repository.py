from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.integrations.bizwy.constants import SyncStatus
from app.models.expense_sync import ExpenseSync
from app.repositories.base_repository import BaseRepository


class ExpenseSyncRepository(BaseRepository[ExpenseSync]):

    def __init__(self) -> None:
        super().__init__(ExpenseSync)

    def exists(self, db: Session, expense_id: int) -> bool:
        return self.get(db, expense_id=expense_id) is not None

    def get(self, db: Session, expense_id: int) -> ExpenseSync | None:
        return super().get(db, expense_id=expense_id)

    def get_by_expense_id(self, db: Session, expense_id: int) -> ExpenseSync | None:
        return self.get(db, expense_id)

    def is_success(self, db: Session, expense_id: int) -> bool:
        record = self.get(db, expense_id)
        return record is not None and record.sync_status == SyncStatus.SUCCESS.value

    def is_accrued(self, db: Session, expense_id: int) -> bool:
        record = self.get(db, expense_id)
        return record is not None and record.sync_status == SyncStatus.ACCRUED.value

    def create_pending(self, db: Session, expense_id: int) -> ExpenseSync:
        return self.create(
            db,
            ExpenseSync(
                expense_id=expense_id,
                journal_id=None,
                sync_status=SyncStatus.PENDING.value,
                retry_count=0,
            ),
        )

    def mark_success(
        self,
        db: Session,
        expense_id: int,
        journal_id: int,
        settlement_journal_id: int | None = None,
    ) -> ExpenseSync:
        record = self._get_or_raise(db, expense_id)
        record.journal_id = journal_id
        if settlement_journal_id is not None:
            record.settlement_journal_id = settlement_journal_id
        record.sync_status = SyncStatus.SUCCESS.value
        record.synced_at = datetime.now(timezone.utc)
        record.error_message = None
        return self.update(db, record)

    def mark_accrued(
        self,
        db: Session,
        expense_id: int,
        journal_id: int,
    ) -> ExpenseSync:
        record = self._get_or_raise(db, expense_id)
        record.journal_id = journal_id
        record.sync_status = SyncStatus.ACCRUED.value
        record.synced_at = datetime.now(timezone.utc)
        record.error_message = None
        return self.update(db, record)

    def mark_failed(
        self,
        db: Session,
        expense_id: int,
        error_message: str,
    ) -> ExpenseSync:
        record = self._get_or_raise(db, expense_id)
        record.sync_status = SyncStatus.FAILED.value
        record.retry_count += 1
        record.error_message = error_message
        return self.update(db, record)

    def mark_processing(self, db: Session, expense_id: int) -> ExpenseSync:
        record = self.get(db, expense_id)
        if record is None:
            return self.create_pending(db, expense_id)
        record.sync_status = SyncStatus.PROCESSING.value
        record.error_message = None
        return self.update(db, record)

    def attach_journal(
        self,
        db: Session,
        expense_id: int,
        journal_id: int,
    ) -> ExpenseSync:
        record = self._get_or_raise(db, expense_id)
        record.journal_id = journal_id
        return self.update(db, record)

    def attach_settlement_journal(
        self,
        db: Session,
        expense_id: int,
        settlement_journal_id: int,
    ) -> ExpenseSync:
        record = self._get_or_raise(db, expense_id)
        record.settlement_journal_id = settlement_journal_id
        return self.update(db, record)

    def _get_or_raise(self, db: Session, expense_id: int) -> ExpenseSync:
        record = self.get(db, expense_id)
        if record is None:
            raise ValueError(f"Expense sync record not found for expense {expense_id}.")
        return record
