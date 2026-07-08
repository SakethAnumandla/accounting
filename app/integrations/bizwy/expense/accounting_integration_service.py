"""
Expense Accounting Integration Service

Bridge between Bizwy expense integration and the Accounting Engine.
This is the only service that coordinates both sides.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.integrations.bizwy.common.exceptions import ValidationException
from app.integrations.bizwy.constants import SyncStatus
from app.integrations.bizwy.expense.schemas import BizwyExpense
from app.integrations.bizwy.expense.service import ExpenseService
from app.integrations.bizwy.expense.sync_result import SyncExpenseOutcome
from app.services.expense_sync_service import ExpenseSyncService
from app.services.journal_posting_service import JournalPostingService
from app.services.journal_service import JournalService


class ExpenseAccountingIntegrationService:
    """
    Orchestrates Bizwy expense sync into journals and the general ledger.

    Unapproved expenses:
        Debit expense account, credit accrued payable (no cash credit).

    Approved expenses:
        If previously accrued → debit payable, credit cash.
        If directly approved → debit expense, credit cash.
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
        record = self.expense_sync_service.get(db, expense.id)
        validator = self.expense_service.validator

        if record and record.sync_status == SyncStatus.SUCCESS.value:
            return SyncExpenseOutcome.SKIPPED

        if record and record.sync_status == SyncStatus.ACCRUED.value:
            if not validator.is_approved(expense):
                return SyncExpenseOutcome.SKIPPED
            return self._settle_accrued_expense(db, expense, record)

        try:
            validator.validate_common(expense)
        except ValidationException:
            return SyncExpenseOutcome.SKIPPED

        if validator.is_approved(expense):
            return self._post_approved_expense(db, expense, record)

        if validator.can_accrue(expense):
            return self._accrue_expense(db, expense, record)

        return SyncExpenseOutcome.SKIPPED

    def _accrue_expense(
        self,
        db: Session,
        expense: BizwyExpense,
        record,
    ) -> SyncExpenseOutcome:
        try:
            self.expense_service.validator.validate_for_accrual(expense)
        except ValidationException:
            return SyncExpenseOutcome.SKIPPED

        record = self.expense_sync_service.ensure_pending(db, expense.id)
        journal_id: int | None = record.journal_id

        try:
            if journal_id is None:
                event = self.expense_service.mapper.to_accrual_event(db, expense)
                journal_id = self._create_journal(db, expense, event)
                self.expense_sync_service.attach_journal(db, expense.id, journal_id)

            self._post_journal(db, expense, journal_id)
            self.expense_sync_service.mark_accrued(db, expense.id, journal_id)
            db.commit()
            return SyncExpenseOutcome.SUCCESS

        except Exception as exc:
            return self._handle_failure(db, expense, journal_id, exc)

    def _settle_accrued_expense(
        self,
        db: Session,
        expense: BizwyExpense,
        record,
    ) -> SyncExpenseOutcome:
        try:
            self.expense_service.validator.validate_for_settlement(expense)
        except ValidationException:
            return SyncExpenseOutcome.SKIPPED

        accrual_journal_id = record.journal_id
        settlement_journal_id: int | None = record.settlement_journal_id

        try:
            if settlement_journal_id is None:
                event = self.expense_service.mapper.to_settlement_event(db, expense)
                settlement_journal_id = self._create_journal(db, expense, event)
                self.expense_sync_service.attach_settlement_journal(
                    db,
                    expense.id,
                    settlement_journal_id,
                )

            self._post_journal(db, expense, settlement_journal_id)
            self.expense_sync_service.mark_success(
                db,
                expense.id,
                accrual_journal_id,
                settlement_journal_id=settlement_journal_id,
            )
            db.commit()
            return SyncExpenseOutcome.SUCCESS

        except Exception as exc:
            return self._handle_failure(
                db,
                expense,
                accrual_journal_id,
                exc,
                settlement_journal_id=settlement_journal_id,
            )

    def _post_approved_expense(
        self,
        db: Session,
        expense: BizwyExpense,
        record,
    ) -> SyncExpenseOutcome:
        try:
            self.expense_service.validator.validate_for_settlement(expense)
        except ValidationException:
            return SyncExpenseOutcome.SKIPPED

        record = self.expense_sync_service.ensure_pending(db, expense.id)
        journal_id: int | None = record.journal_id

        try:
            if journal_id is None:
                event = self.expense_service.mapper.to_accounting_event(db, expense)
                journal_id = self._create_journal(db, expense, event)
                self.expense_sync_service.attach_journal(db, expense.id, journal_id)

            self._post_journal(db, expense, journal_id)
            self.expense_sync_service.mark_success(db, expense.id, journal_id)
            db.commit()
            return SyncExpenseOutcome.SUCCESS

        except Exception as exc:
            return self._handle_failure(db, expense, journal_id, exc)

    def _create_journal(self, db: Session, expense: BizwyExpense, event):
        result = self.journal_service.create_from_accounting_event(db, event)
        if result.data is None:
            raise ValidationException(
                f"Failed to create journal for expense {expense.id}."
            )
        return result.data.id

    def _post_journal(self, db: Session, expense: BizwyExpense, journal_id: int) -> None:
        post_result = self.journal_posting_service.post(db, journal_id)
        if post_result.data is None:
            raise ValidationException(
                f"Failed to post journal for expense {expense.id}."
            )

    def _handle_failure(
        self,
        db: Session,
        expense: BizwyExpense,
        journal_id: int | None,
        exc: Exception,
        settlement_journal_id: int | None = None,
    ) -> SyncExpenseOutcome:
        db.rollback()
        self.expense_sync_service.ensure_pending(db, expense.id)
        if journal_id is not None:
            self.expense_sync_service.attach_journal(db, expense.id, journal_id)
        if settlement_journal_id is not None:
            self.expense_sync_service.attach_settlement_journal(
                db,
                expense.id,
                settlement_journal_id,
            )
        self.expense_sync_service.mark_failed(db, expense.id, str(exc))
        db.commit()
        return SyncExpenseOutcome.FAILED

    def close(self) -> None:
        self.expense_service.close()
