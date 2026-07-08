"""
Order Mapper

Converts Bizwy Order DTO into an internal Accounting Order model
and Accounting Event.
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
from app.integrations.bizwy.order.schemas import BizwyOrder
from app.services.account_mapping_service import AccountMappingService

ORDER_EVENT_TYPE = "ORDER"
ORDER_REFUND_EVENT_TYPE = "ORDER_REFUND"


@dataclass(slots=True)
class AccountingOrder:
    reference_id: int
    reference_number: Optional[str]
    customer_name: Optional[str]
    transaction_date: datetime
    amount: Decimal
    tax_amount: Decimal
    gst_amount: Decimal
    discount_amount: Decimal
    payment_mode: Optional[str]
    currency: str
    financial_year: Optional[str]
    description: Optional[str]
    is_refund: bool


class OrderMapper:
    """Maps Bizwy Order to Accounting Order and Accounting Event."""

    def __init__(
        self,
        mapping_service: AccountMappingService | None = None,
    ) -> None:
        self.mapping_service = mapping_service

    def to_accounting(self, order: BizwyOrder) -> AccountingOrder:
        tax_amount = Decimal(str(order.gst_amount or order.tax_amount or 0))
        return AccountingOrder(
            reference_id=order.id,
            reference_number=order.order_number,
            customer_name=order.customer_name,
            transaction_date=order.order_date,
            amount=Decimal(str(order.order_amount)),
            tax_amount=tax_amount,
            gst_amount=tax_amount,
            discount_amount=Decimal(str(order.discount_amount)),
            payment_mode=order.payment_mode,
            currency=order.currency_code or "INR",
            financial_year=order.financial_year,
            description=order.description,
            is_refund=order.is_refund(),
        )

    def to_accounting_event(
        self,
        db: Session,
        order: BizwyOrder,
    ) -> AccountingEvent:
        if self.mapping_service is None:
            raise MappingException("AccountMappingService is required.")

        accounting = self.to_accounting(order)
        narration = accounting.description or (
            f"Refund — {accounting.customer_name or accounting.reference_number}"
            if accounting.is_refund
            else f"Sale — {accounting.customer_name or accounting.reference_number}"
        )
        tax_amount = accounting.gst_amount or accounting.tax_amount
        net_amount = accounting.amount - tax_amount

        if accounting.is_refund:
            entries = self._build_refund_entries(
                db=db,
                accounting=accounting,
                narration=narration,
                net_amount=net_amount,
                tax_amount=tax_amount,
            )
            event_type = ORDER_REFUND_EVENT_TYPE
        else:
            entries = self._build_sale_entries(
                db=db,
                accounting=accounting,
                narration=narration,
                net_amount=net_amount,
                tax_amount=tax_amount,
            )
            event_type = ORDER_EVENT_TYPE

        payment_account = self.mapping_service.resolve_payment_for_order(
            db,
            payment_mode=accounting.payment_mode,
        )

        return AccountingEvent(
            event_type=event_type,
            source=IntegrationModule.ORDER.value,
            reference_id=str(accounting.reference_id),
            reference_number=accounting.reference_number,
            transaction_date=accounting.transaction_date,
            currency=accounting.currency,
            narration=narration,
            entries=entries,
            metadata={
                "integration": IntegrationSource.BIZWY.value,
                "payment_mode": accounting.payment_mode,
                "customer_name": accounting.customer_name,
                "is_refund": accounting.is_refund,
                "payment_mapping_id": payment_account.mapping.id,
                "payment_account_id": payment_account.account.id,
            },
        )

    def _build_sale_entries(
        self,
        *,
        db: Session,
        accounting: AccountingOrder,
        narration: str,
        net_amount: Decimal,
        tax_amount: Decimal,
    ) -> list[AccountingEntry]:
        payment = self.mapping_service.resolve_payment_for_order(
            db,
            payment_mode=accounting.payment_mode,
        )
        revenue = self.mapping_service.resolve_sales_revenue_account(db)

        entries = [
            AccountingEntry(
                account_id=payment.account.id,
                account_code=payment.account.account_code,
                account_name=payment.account.account_name,
                debit=accounting.amount,
                narration=narration,
            ),
            AccountingEntry(
                account_id=revenue.id,
                account_code=revenue.account_code,
                account_name=revenue.account_name,
                credit=net_amount,
                narration=narration,
            ),
        ]

        if tax_amount > 0:
            gst_account = self.mapping_service.resolve_output_gst_account(db)
            if gst_account is None:
                raise MappingException(
                    "Output GST account mapping is required when tax is present."
                )
            entries.append(
                AccountingEntry(
                    account_id=gst_account.id,
                    account_code=gst_account.account_code,
                    account_name=gst_account.account_name,
                    credit=tax_amount,
                    narration=f"Output GST — {narration}",
                )
            )

        return entries

    def _build_refund_entries(
        self,
        *,
        db: Session,
        accounting: AccountingOrder,
        narration: str,
        net_amount: Decimal,
        tax_amount: Decimal,
    ) -> list[AccountingEntry]:
        payment = self.mapping_service.resolve_payment_for_order(
            db,
            payment_mode=accounting.payment_mode,
        )
        sales_return = self.mapping_service.resolve_sales_return_account(db)

        entries = [
            AccountingEntry(
                account_id=sales_return.id,
                account_code=sales_return.account_code,
                account_name=sales_return.account_name,
                debit=net_amount,
                narration=narration,
            ),
        ]

        if tax_amount > 0:
            gst_account = self.mapping_service.resolve_output_gst_account(db)
            if gst_account is None:
                raise MappingException(
                    "Output GST account mapping is required when tax is present."
                )
            entries.append(
                AccountingEntry(
                    account_id=gst_account.id,
                    account_code=gst_account.account_code,
                    account_name=gst_account.account_name,
                    debit=tax_amount,
                    narration=f"Output GST reversal — {narration}",
                )
            )

        entries.append(
            AccountingEntry(
                account_id=payment.account.id,
                account_code=payment.account.account_code,
                account_name=payment.account.account_name,
                credit=accounting.amount,
                narration=narration,
            )
        )
        return entries
