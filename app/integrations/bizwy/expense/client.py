"""
Bizwy Expense Client

Responsible only for communicating with
Bizwy Expense APIs.

NO accounting logic should exist here.
"""

from __future__ import annotations

from typing import Any

from app.integrations.bizwy.common.client import BizwyClient
from app.integrations.bizwy.expense.schemas import (
    BizwyExpense,
    ExpenseList,
)
from app.integrations.bizwy.utils.helpers import extract_records


class ExpenseClient:

    def __init__(self) -> None:
        self.client = BizwyClient()

    def _parse_expenses(self, response: dict[str, Any] | list[Any]) -> ExpenseList:
        records = extract_records(response)
        return [BizwyExpense.model_validate(expense) for expense in records]

    # ----------------------------------------------------
    # Expenses
    # ----------------------------------------------------

    def get_expenses(self) -> ExpenseList:
        """
        Fetch all expenses.
        """

        response = self.client.get("/expenses")
        return self._parse_expenses(response)

    def get_draft_expenses(self) -> ExpenseList:
        """
        Fetch draft expenses.
        """

        response = self.client.get("/expenses/drafts")
        return self._parse_expenses(response)

    def get_pending_approvals(self) -> ExpenseList:
        """
        Fetch pending approval expenses.
        """

        response = self.client.get(
            "/expenses/approvals/pending"
        )
        return self._parse_expenses(response)

    # ----------------------------------------------------
    # Master Data
    # ----------------------------------------------------

    def get_categories(self):
        return self.client.get("/categories")

    def get_payment_modes(self):
        return self.client.get("/payment-modes")

    def get_tax_types(self):
        return self.client.get("/tax/types")

    def get_tax_configuration(self):
        return self.client.get("/tax/config")

    # ----------------------------------------------------
    # Wallet
    # ----------------------------------------------------

    def get_wallet_balance(self):
        return self.client.get("/wallet/balance")

    def get_wallet_transactions(self):
        return self.client.get("/wallet/transactions")

    # ----------------------------------------------------
    # OCR
    # ----------------------------------------------------

    def get_ocr_bills(self):
        return self.client.get("/ocr/bills")
