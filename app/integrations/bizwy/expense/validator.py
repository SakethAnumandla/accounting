"""
Expense Validator

Validates Bizwy expenses before they are
processed by the Accounting Engine.
"""

from __future__ import annotations

from app.integrations.bizwy.common.exceptions import (
    ValidationException,
)
from app.integrations.bizwy.expense.schemas import BizwyExpense


class ExpenseValidator:
    """
    Validates expense data received from Bizwy.

    Unapproved expenses are accrued (debit expense, credit payable).
    Approved expenses settle cash (credit payment account).
    """

    APPROVED_STATUS = {
        "approved",
    }

    ACCRUAL_STATUSES = {
        "draft",
        "pending",
        "submitted",
        "processing",
    }

    def is_approved(self, expense: BizwyExpense) -> bool:
        return expense.status.lower() in self.APPROVED_STATUS

    def can_accrue(self, expense: BizwyExpense) -> bool:
        status = expense.status.lower()
        if self.is_approved(expense):
            return False
        return status in self.ACCRUAL_STATUSES or status not in self.APPROVED_STATUS

    def validate_common(self, expense: BizwyExpense) -> None:
        self._validate_amount(expense)
        self._validate_category(expense)
        self._validate_payment_mode(expense)
        self._validate_currency(expense)

    def validate_for_accrual(self, expense: BizwyExpense) -> None:
        self.validate_common(expense)
        if self.is_approved(expense):
            raise ValidationException(
                f"Expense {expense.id} is approved — use settlement flow."
            )

    def validate_for_settlement(self, expense: BizwyExpense) -> None:
        self.validate_common(expense)
        if not self.is_approved(expense):
            raise ValidationException(
                f"Expense {expense.id} is not approved."
            )

    def validate(self, expense: BizwyExpense) -> None:
        """Validate an approved expense for direct posting."""
        self.validate_for_settlement(expense)

    def _validate_amount(
        self,
        expense: BizwyExpense,
    ) -> None:

        if expense.expense_amount <= 0:
            raise ValidationException(
                f"Expense {expense.id} amount must be greater than zero."
            )

    def _validate_category(
        self,
        expense: BizwyExpense,
    ) -> None:

        if not expense.main_category:
            raise ValidationException(
                f"Expense {expense.id} has no category."
            )

    def _validate_payment_mode(
        self,
        expense: BizwyExpense,
    ) -> None:

        if not expense.payment_mode:
            raise ValidationException(
                f"Expense {expense.id} has no payment mode."
            )

    def _validate_currency(
        self,
        expense: BizwyExpense,
    ) -> None:

        if not expense.currency_code:
            raise ValidationException(
                f"Expense {expense.id} has no currency."
            )

    def validate_many(
        self,
        expenses: list[BizwyExpense],
    ) -> list[BizwyExpense]:
        """
        Returns only valid approved expenses.
        Invalid expenses are skipped.
        """

        valid_expenses = []

        for expense in expenses:

            try:
                self.validate(expense)
                valid_expenses.append(expense)

            except ValidationException:
                continue

        return valid_expenses
