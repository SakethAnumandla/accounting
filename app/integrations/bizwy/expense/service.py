"""
Expense Service

Bizwy expense integration only — fetch, validate, and map expenses.
Accounting orchestration lives in ExpenseAccountingIntegrationService.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.integrations.bizwy.events.accounting_event import AccountingEvent
from app.integrations.bizwy.expense.client import ExpenseClient
from app.integrations.bizwy.expense.mapper import (
    AccountingExpense,
    ExpenseMapper,
)
from app.integrations.bizwy.expense.validator import ExpenseValidator
from app.services.account_mapping_service import AccountMappingService


class ExpenseService:
    """
    Handles Bizwy expense API integration workflow.
    """

    def __init__(
        self,
        mapping_service: AccountMappingService | None = None,
        client: ExpenseClient | None = None,
        validator: ExpenseValidator | None = None,
        mapper: ExpenseMapper | None = None,
    ) -> None:
        self.client = client or ExpenseClient()
        self.validator = validator or ExpenseValidator()
        self.mapper = mapper or ExpenseMapper(mapping_service=mapping_service)

    # ---------------------------------------------------------
    # Fetch All Approved Expenses
    # ---------------------------------------------------------

    def get_accounting_expenses(
        self,
    ) -> list[AccountingExpense]:
        expenses = self.client.get_expenses()
        valid_expenses = self.validator.validate_many(expenses)
        return [
            self.mapper.to_accounting(expense)
            for expense in valid_expenses
        ]

    def get_accounting_events(
        self,
        db: Session,
    ) -> list[AccountingEvent]:
        expenses = self.client.get_expenses()
        valid_expenses = self.validator.validate_many(expenses)
        return [
            self.mapper.to_accounting_event(db, expense)
            for expense in valid_expenses
        ]

    # ---------------------------------------------------------
    # Draft Expenses
    # ---------------------------------------------------------

    def get_draft_expenses(
        self,
    ) -> list[AccountingExpense]:
        expenses = self.client.get_draft_expenses()
        valid_expenses = self.validator.validate_many(expenses)
        return [
            self.mapper.to_accounting(expense)
            for expense in valid_expenses
        ]

    # ---------------------------------------------------------
    # Pending Approvals
    # ---------------------------------------------------------

    def get_pending_approval_expenses(
        self,
    ) -> list[AccountingExpense]:
        expenses = self.client.get_pending_approvals()
        valid_expenses = self.validator.validate_many(expenses)
        return [
            self.mapper.to_accounting(expense)
            for expense in valid_expenses
        ]

    # ---------------------------------------------------------
    # Master Data
    # ---------------------------------------------------------

    def get_categories(self):
        return self.client.get_categories()

    def get_payment_modes(self):
        return self.client.get_payment_modes()

    def get_tax_types(self):
        return self.client.get_tax_types()

    def get_tax_configuration(self):
        return self.client.get_tax_configuration()

    # ---------------------------------------------------------
    # Wallet
    # ---------------------------------------------------------

    def get_wallet_balance(self):
        return self.client.get_wallet_balance()

    def get_wallet_transactions(self):
        return self.client.get_wallet_transactions()

    def close(self) -> None:
        self.client.client.close()
