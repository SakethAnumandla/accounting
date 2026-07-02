"""
Expense Accounting Integration Service

Bridge between Bizwy expense integration and the Accounting Engine.
This is the only service that coordinates both sides.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.integrations.bizwy.common.exceptions import ValidationException
from app.integrations.bizwy.expense.schemas import BizwyExpense
from app.integrations.bizwy.expense.service import ExpenseService
from app.integrations.bizwy.expense.sync_result import SyncExpenseOutcome
from app.services.expense_sync_service import ExpenseSyncService
from app.services.journal_posting_service import JournalPostingService
from app.services.journal_service import JournalService


class ExpenseAccountingIntegrationService:
    """
    Orchestrates Bizwy expense sync into journals and the general ledger.
    """

    def __init__(
        self,
        expense_service: ExpenseService,
        journal_service: JournalService,
        journal_posting_service: JournalPostingService,
        expense_sync_service: ExpenseSyncService,
    ) -> None:
        self.expense_service = expense_service
        self.journal_service = journal_service
        self.journal_posting_service = journal_posting_service
        self.expense_sync_service = expense_sync_service

    def sync_expense(
        self,
        db: Session,
        expense: BizwyExpense,
    ) -> SyncExpenseOutcome:
        if self.expense_sync_service.is_synced(db, expense.id):
            return SyncExpenseOutcome.SKIPPED

        try:
            self.expense_service.validator.validate(expense)
        except ValidationException:
            return SyncExpenseOutcome.SKIPPED

        record = self.expense_sync_service.ensure_pending(db, expense.id)
        journal_id: int | None = record.journal_id

        try:
            if journal_id is None:
                event = self.expense_service.mapper.to_accounting_event(
                    db,
                    expense,
                )
                result = self.journal_service.create_from_accounting_event(
                    db,
                    event,
                )
                if result.data is None:
                    raise ValidationException(
                        f"Failed to create journal for expense {expense.id}."
                    )
                journal_id = result.data.id
                self.expense_sync_service.attach_journal(
                    db,
                    expense.id,
                    journal_id,
                )

            post_result = self.journal_posting_service.post(db, journal_id)
            if post_result.data is None:
                raise ValidationException(
                    f"Failed to post journal for expense {expense.id}."
                )

            self.expense_sync_service.mark_success(db, expense.id, journal_id)
            db.commit()
            return SyncExpenseOutcome.SUCCESS

        except Exception as exc:
            db.rollback()
            self.expense_sync_service.ensure_pending(db, expense.id)
            if journal_id is not None:
                self.expense_sync_service.attach_journal(
                    db,
                    expense.id,
                    journal_id,
                )
            self.expense_sync_service.mark_failed(db, expense.id, str(exc))
            db.commit()
            return SyncExpenseOutcome.FAILED

    def close(self) -> None:
        self.expense_service.close()
