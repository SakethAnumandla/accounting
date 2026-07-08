from datetime import date
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants import AccountType
from app.models.chart_of_account import ChartOfAccount
from app.models.general_ledger import GeneralLedger
from app.repositories.base_repository import BaseRepository


class BalanceSheetRepository(BaseRepository[ChartOfAccount]):

    def __init__(self) -> None:
        super().__init__(ChartOfAccount)

    def get_assets(
        self,
        db: Session,
        *,
        as_of_date: date | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        # Prefer as-of semantics; ignore start_date for the sheet equation.
        cutoff = as_of_date or end_date
        return self._accounts_by_type(
            db,
            AccountType.ASSET,
            func.coalesce(
                func.sum(GeneralLedger.debit - GeneralLedger.credit),
                0,
            ),
            as_of_date=cutoff,
        )

    def get_liabilities(
        self,
        db: Session,
        *,
        as_of_date: date | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        cutoff = as_of_date or end_date
        return self._accounts_by_type(
            db,
            AccountType.LIABILITY,
            func.coalesce(
                func.sum(GeneralLedger.credit - GeneralLedger.debit),
                0,
            ),
            as_of_date=cutoff,
        )

    def get_equity(
        self,
        db: Session,
        *,
        as_of_date: date | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        cutoff = as_of_date or end_date
        return self._accounts_by_type(
            db,
            AccountType.EQUITY,
            func.coalesce(
                func.sum(GeneralLedger.credit - GeneralLedger.debit),
                0,
            ),
            as_of_date=cutoff,
        )

    def get_net_income(
        self,
        db: Session,
        *,
        as_of_date: date | None = None,
    ) -> Decimal:
        """Unclosed P&L (credits − debits on revenue/expense) as of date."""
        revenue = self._type_net(
            db,
            AccountType.REVENUE,
            credit_normal=True,
            as_of_date=as_of_date,
        )
        expense = self._type_net(
            db,
            AccountType.EXPENSE,
            credit_normal=False,
            as_of_date=as_of_date,
        )
        return revenue - expense

    def _type_net(
        self,
        db: Session,
        account_type: AccountType,
        *,
        credit_normal: bool,
        as_of_date: date | None,
    ) -> Decimal:
        if credit_normal:
            amount_expr = func.coalesce(
                func.sum(GeneralLedger.credit - GeneralLedger.debit),
                0,
            )
        else:
            amount_expr = func.coalesce(
                func.sum(GeneralLedger.debit - GeneralLedger.credit),
                0,
            )
        query = (
            db.query(amount_expr)
            .join(
                ChartOfAccount,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(ChartOfAccount.account_type == account_type)
        )
        if as_of_date is not None:
            query = query.filter(GeneralLedger.posting_date <= as_of_date)
        result = query.scalar()
        return Decimal(str(result or 0))

    def _accounts_by_type(
        self,
        db: Session,
        account_type: AccountType,
        amount_expr,
        *,
        as_of_date: date | None = None,
    ):
        query = (
            db.query(
                ChartOfAccount.account_code.label("account_code"),
                ChartOfAccount.account_name.label("account_name"),
                amount_expr.label("amount"),
            )
            .join(
                GeneralLedger,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(ChartOfAccount.account_type == account_type)
        )

        if as_of_date is not None:
            query = query.filter(GeneralLedger.posting_date <= as_of_date)

        return (
            query.group_by(
                ChartOfAccount.account_code,
                ChartOfAccount.account_name,
            )
            .order_by(ChartOfAccount.account_code)
            .all()
        )
