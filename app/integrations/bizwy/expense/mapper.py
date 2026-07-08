"""
Expense Mapper

Converts Bizwy Expense DTO into an internal
Accounting Expense model and Accounting Event.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session

from app.integrations.bizwy.common.exceptions import MappingException
from app.integrations.bizwy.constants import IntegrationModule, IntegrationSource
from app.integrations.bizwy.events.accounting_event import (
    AccountingEntry,
    AccountingEvent,
)
from app.integrations.bizwy.expense.schemas import BizwyExpense
from app.services.account_mapping_service import AccountMappingService

EXPENSE_EVENT_TYPE = "EXPENSE"
EXPENSE_ACCRUAL_EVENT_TYPE = "EXPENSE_ACCRUAL"
EXPENSE_SETTLEMENT_EVENT_TYPE = "EXPENSE_SETTLEMENT"


@dataclass(slots=True)
class AccountingExpense:
    """
    Normalized Expense Model.

    The Accounting Engine should only work with this model.
    It must never directly depend on BizwyExpense.
    """

    reference_id: int
    reference_number: Optional[str]

    expense_name: str

    vendor_name: Optional[str]

    transaction_date: datetime

    amount: Decimal

    tax_amount: Decimal

    gst_amount: Decimal

    discount_amount: Decimal

    payment_mode: Optional[str]

    currency: str

    category: str

    sub_category: Optional[str]

    financial_year: Optional[str]

    description: Optional[str]

    approved: bool

    approved_at: Optional[datetime]

    itc_eligible: bool

    upload_method: Optional[str]


class ExpenseMapper:
    """
    Maps Bizwy Expense to Accounting Expense and Accounting Event.
    """

    def __init__(
        self,
        mapping_service: AccountMappingService | None = None,
    ) -> None:
        self.mapping_service = mapping_service

    def to_accounting(
        self,
        expense: BizwyExpense,
    ) -> AccountingExpense:

        return AccountingExpense(

            reference_id=expense.id,

            reference_number=expense.expense_number,

            expense_name=expense.expense_name
            or expense.bill_name
            or "Expense",

            vendor_name=expense.vendor_name,

            transaction_date=expense.expense_date,

            amount=Decimal(str(expense.expense_amount)),

            tax_amount=Decimal(str(expense.tax_amount)),

            gst_amount=Decimal(
                str(expense.gst_amount or 0)
            ),

            discount_amount=Decimal(
                str(expense.discount_amount)
            ),

            payment_mode=expense.payment_mode,

            currency=expense.currency_code,

            category=expense.main_category,

            sub_category=expense.sub_category,

            financial_year=expense.financial_year,

            description=expense.description,

            approved=expense.status.lower() == "approved",

            approved_at=expense.approved_at,

            itc_eligible=expense.itc_eligible,

            upload_method=expense.upload_method,
        )

    def to_accounting_event(
        self,
        db: Session,
        expense: BizwyExpense,
    ) -> AccountingEvent:
        """Approved expense: debit expense, credit cash/payment account."""
        if self.mapping_service is None:
            raise MappingException("AccountMappingService is required.")

        accounting = self.to_accounting(expense)
        resolved = self.mapping_service.resolve_for_expense(
            db,
            category=accounting.category,
            payment_mode=accounting.payment_mode,
            sub_category=accounting.sub_category,
        )

        narration = accounting.description or accounting.expense_name
        tax_amount = accounting.gst_amount or accounting.tax_amount
        net_amount = accounting.amount - tax_amount
        entries = self._build_expense_debit_entries(
            db=db,
            accounting=accounting,
            narration=narration,
            debit_account=resolved.debit_account,
            net_amount=net_amount,
            tax_amount=tax_amount,
        )
        entries.append(
            AccountingEntry(
                account_id=resolved.credit_account.id,
                account_code=resolved.credit_account.account_code,
                account_name=resolved.credit_account.account_name,
                credit=accounting.amount,
                narration=narration,
            )
        )

        return self._build_event(
            accounting=accounting,
            event_type=EXPENSE_EVENT_TYPE,
            narration=narration,
            entries=entries,
            resolved=resolved,
        )

    def to_accrual_event(
        self,
        db: Session,
        expense: BizwyExpense,
    ) -> AccountingEvent:
        """Unapproved expense: debit expense, credit accrued payable (no cash yet)."""
        if self.mapping_service is None:
            raise MappingException("AccountMappingService is required.")

        accounting = self.to_accounting(expense)
        resolved = self.mapping_service.resolve_for_expense(
            db,
            category=accounting.category,
            payment_mode=accounting.payment_mode,
            sub_category=accounting.sub_category,
        )
        payable_account = self.mapping_service.resolve_accrued_payable_account(db)

        narration = accounting.description or accounting.expense_name
        tax_amount = accounting.gst_amount or accounting.tax_amount
        net_amount = accounting.amount - tax_amount
        entries = self._build_expense_debit_entries(
            db=db,
            accounting=accounting,
            narration=narration,
            debit_account=resolved.debit_account,
            net_amount=net_amount,
            tax_amount=tax_amount,
        )
        entries.append(
            AccountingEntry(
                account_id=payable_account.id,
                account_code=payable_account.account_code,
                account_name=payable_account.account_name,
                credit=accounting.amount,
                narration=f"Accrued — {narration}",
            )
        )

        return self._build_event(
            accounting=accounting,
            event_type=EXPENSE_ACCRUAL_EVENT_TYPE,
            narration=f"Accrued expense — {narration}",
            entries=entries,
            resolved=resolved,
            extra_metadata={"payable_account_id": payable_account.id},
        )

    def to_settlement_event(
        self,
        db: Session,
        expense: BizwyExpense,
    ) -> AccountingEvent:
        """Approved expense settlement: debit accrued payable, credit cash."""
        if self.mapping_service is None:
            raise MappingException("AccountMappingService is required.")

        accounting = self.to_accounting(expense)
        resolved = self.mapping_service.resolve_for_expense(
            db,
            category=accounting.category,
            payment_mode=accounting.payment_mode,
            sub_category=accounting.sub_category,
        )
        payable_account = self.mapping_service.resolve_accrued_payable_account(db)

        narration = accounting.description or accounting.expense_name
        entries = [
            AccountingEntry(
                account_id=payable_account.id,
                account_code=payable_account.account_code,
                account_name=payable_account.account_name,
                debit=accounting.amount,
                narration=f"Settlement — {narration}",
            ),
            AccountingEntry(
                account_id=resolved.credit_account.id,
                account_code=resolved.credit_account.account_code,
                account_name=resolved.credit_account.account_name,
                credit=accounting.amount,
                narration=f"Payment — {narration}",
            ),
        ]

        return self._build_event(
            accounting=accounting,
            event_type=EXPENSE_SETTLEMENT_EVENT_TYPE,
            narration=f"Expense payment — {narration}",
            entries=entries,
            resolved=resolved,
            extra_metadata={"payable_account_id": payable_account.id},
        )

    def _build_event(
        self,
        *,
        accounting: AccountingExpense,
        event_type: str,
        narration: str,
        entries: list[AccountingEntry],
        resolved,
        extra_metadata: dict | None = None,
    ) -> AccountingEvent:
        metadata = {
            "integration": IntegrationSource.BIZWY.value,
            "category": accounting.category,
            "sub_category": accounting.sub_category,
            "payment_mode": accounting.payment_mode,
            "vendor_name": accounting.vendor_name,
            "mapping_id": resolved.mapping.id,
            "debit_account_id": resolved.debit_account.id,
            "credit_account_id": resolved.credit_account.id,
            "approved": accounting.approved,
        }
        if extra_metadata:
            metadata.update(extra_metadata)

        return AccountingEvent(
            event_type=event_type,
            source=IntegrationModule.EXPENSE.value,
            reference_id=str(accounting.reference_id),
            reference_number=accounting.reference_number,
            transaction_date=accounting.transaction_date,
            currency=accounting.currency,
            narration=narration,
            entries=entries,
            metadata=metadata,
        )

    def _build_expense_debit_entries(
        self,
        *,
        db: Session,
        accounting: AccountingExpense,
        narration: str,
        debit_account,
        net_amount: Decimal,
        tax_amount: Decimal,
    ) -> list[AccountingEntry]:
        entries = [
            AccountingEntry(
                account_id=debit_account.id,
                account_code=debit_account.account_code,
                account_name=debit_account.account_name,
                debit=net_amount,
                narration=narration,
            ),
        ]

        if tax_amount > 0:
            gst_account = self.mapping_service.resolve_input_gst_account(db)
            if gst_account is None:
                raise MappingException(
                    "Input GST account mapping is required when tax is present."
                )
            entries.append(
                AccountingEntry(
                    account_id=gst_account.id,
                    account_code=gst_account.account_code,
                    account_name=gst_account.account_name,
                    debit=tax_amount,
                    narration=f"Input GST — {narration}",
                )
            )

        return entries

    def _build_entries(
        self,
        *,
        db: Session,
        accounting: AccountingExpense,
        narration: str,
        debit_account,
        credit_account,
        net_amount: Decimal,
        tax_amount: Decimal,
    ) -> list[AccountingEntry]:
        entries = self._build_expense_debit_entries(
            db=db,
            accounting=accounting,
            narration=narration,
            debit_account=debit_account,
            net_amount=net_amount,
            tax_amount=tax_amount,
        )

        entries.append(
            AccountingEntry(
                account_id=credit_account.id,
                account_code=credit_account.account_code,
                account_name=credit_account.account_name,
                credit=accounting.amount,
                narration=narration,
            )
        )
        return entries
