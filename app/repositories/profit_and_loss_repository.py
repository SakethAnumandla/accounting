from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants import AccountType
from app.models.chart_of_account import ChartOfAccount
from app.models.general_ledger import GeneralLedger
from app.repositories.base_repository import BaseRepository


class ProfitAndLossRepository(BaseRepository[ChartOfAccount]):

    def __init__(self) -> None:
        super().__init__(ChartOfAccount)

    def get_revenue_accounts(
        self,
        db: Session,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        return self._accounts_by_type(
            db,
            AccountType.REVENUE,
            func.coalesce(
                func.sum(GeneralLedger.credit - GeneralLedger.debit),
                0,
            ),
            start_date=start_date,
            end_date=end_date,
        )

    def get_expense_accounts(
        self,
        db: Session,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        return self._accounts_by_type(
            db,
            AccountType.EXPENSE,
            func.coalesce(
                func.sum(GeneralLedger.debit - GeneralLedger.credit),
                0,
            ),
            start_date=start_date,
            end_date=end_date,
        )

    def _accounts_by_type(
        self,
        db: Session,
        account_type: AccountType,
        amount_expr,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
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

        if start_date is not None:
            query = query.filter(GeneralLedger.posting_date >= start_date)
        if end_date is not None:
            query = query.filter(GeneralLedger.posting_date <= end_date)

        return (
            query.group_by(
                ChartOfAccount.account_code,
                ChartOfAccount.account_name,
            )
            .order_by(ChartOfAccount.account_code)
            .all()
        )
