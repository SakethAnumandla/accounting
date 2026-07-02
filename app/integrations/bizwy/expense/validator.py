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
    """

    VALID_STATUS = {
        "approved",
    }

    def validate(self, expense: BizwyExpense) -> None:
        """
        Validate a Bizwy expense.

        Raises:
            ValidationException
        """

        self._validate_status(expense)

        self._validate_amount(expense)

        self._validate_category(expense)

        self._validate_payment_mode(expense)

        self._validate_currency(expense)

    # ---------------------------------------------------------
    # Status
    # ---------------------------------------------------------

    def _validate_status(
        self,
        expense: BizwyExpense,
    ) -> None:

        if expense.status.lower() not in self.VALID_STATUS:
            raise ValidationException(
                f"Expense {expense.id} is not approved."
            )

    # ---------------------------------------------------------
    # Amount
    # ---------------------------------------------------------

    def _validate_amount(
        self,
        expense: BizwyExpense,
    ) -> None:

        if expense.expense_amount <= 0:
            raise ValidationException(
                f"Expense {expense.id} amount must be greater than zero."
            )

    # ---------------------------------------------------------
    # Category
    # ---------------------------------------------------------

    def _validate_category(
        self,
        expense: BizwyExpense,
    ) -> None:

        if not expense.main_category:
            raise ValidationException(
                f"Expense {expense.id} has no category."
            )

    # ---------------------------------------------------------
    # Payment Mode
    # ---------------------------------------------------------

    def _validate_payment_mode(
        self,
        expense: BizwyExpense,
    ) -> None:

        if not expense.payment_mode:
            raise ValidationException(
                f"Expense {expense.id} has no payment mode."
            )

    # ---------------------------------------------------------
    # Currency
    # ---------------------------------------------------------

    def _validate_currency(
        self,
        expense: BizwyExpense,
    ) -> None:

        if not expense.currency_code:
            raise ValidationException(
                f"Expense {expense.id} has no currency."
            )

    # ---------------------------------------------------------
    # Helper
    # ---------------------------------------------------------

    def validate_many(
        self,
        expenses: list[BizwyExpense],
    ) -> list[BizwyExpense]:
        """
        Returns only valid expenses.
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
