"""
Expense Synchronization Engine

Coordinates batch sync from Bizwy into the accounting engine
with duplicate protection, retries, and summary reporting.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.integrations.bizwy.expense.accounting_integration_service import (
    ExpenseAccountingIntegrationService,
)
from app.integrations.bizwy.expense.service import ExpenseService
from app.integrations.bizwy.expense.sync_result import (
    ExpenseSyncResult,
    SyncExpenseOutcome,
)


class ExpenseSynchronizationService:
    """Bizwy expense synchronization orchestrator."""

    def __init__(
        self,
        expense_service: ExpenseService,
        integration_service: ExpenseAccountingIntegrationService,
    ) -> None:
        self.expense_service = expense_service
        self.integration_service = integration_service

    def sync_all(self, db: Session) -> ExpenseSyncResult:
        expenses = self.expense_service.client.get_expenses()
        result = ExpenseSyncResult(total=len(expenses))

        for expense in expenses:
            outcome = self.integration_service.sync_expense(db, expense)
            if outcome == SyncExpenseOutcome.SKIPPED:
                result.skipped += 1
            elif outcome == SyncExpenseOutcome.SUCCESS:
                result.processed += 1
            elif outcome == SyncExpenseOutcome.FAILED:
                result.failed += 1
                record = self.integration_service.expense_sync_service.get(
                    db,
                    expense.id,
                )
                if record and record.error_message:
                    result.errors.append(
                        f"Expense {expense.id}: {record.error_message}"
                    )

        return result

    def close(self) -> None:
        self.integration_service.close()
