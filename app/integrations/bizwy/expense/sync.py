"""
Synchronization workflow for Bizwy expenses.

Delegates to ExpenseSynchronizationService for the full
validate → map → journal → post → expense_sync pipeline.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.integrations.bizwy.expense.sync_result import ExpenseSyncResult
from app.integrations.bizwy.expense.sync_service import ExpenseSynchronizationService


class ExpenseSync:
    """Batch sync wrapper around ExpenseSynchronizationService."""

    def __init__(
        self,
        sync_service: ExpenseSynchronizationService,
    ) -> None:
        self.sync_service = sync_service

    def run(self, db: Session) -> ExpenseSyncResult:
        return self.sync_service.sync_all(db)

    def close(self) -> None:
        self.sync_service.close()
