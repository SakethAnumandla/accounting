from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.account_codes import CASH_AND_BANK_CODES
from app.core.constants import CashFlowCategory
from app.models.chart_of_account import ChartOfAccount
from app.models.general_ledger import GeneralLedger
from app.repositories.base_repository import BaseRepository


class CashFlowRepository(BaseRepository[ChartOfAccount]):

    def __init__(self) -> None:
        super().__init__(ChartOfAccount)

    def get_by_category(
        self,
        db: Session,
        category: CashFlowCategory,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        query = (
            db.query(
                ChartOfAccount.account_code.label("account_code"),
                ChartOfAccount.account_name.label("account_name"),
                func.coalesce(
                    func.sum(GeneralLedger.debit - GeneralLedger.credit),
                    0,
                ).label("amount"),
            )
            .join(
                GeneralLedger,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(
                ChartOfAccount.cash_flow_category == category,
                ChartOfAccount.account_code.notin_(list(CASH_AND_BANK_CODES)),
            )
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

    def get_cash_movement(
        self,
        db: Session,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        query = (
            db.query(
                func.coalesce(func.sum(GeneralLedger.debit), 0).label("inflows"),
                func.coalesce(func.sum(GeneralLedger.credit), 0).label("outflows"),
            )
            .join(
                ChartOfAccount,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(ChartOfAccount.account_code.in_(list(CASH_AND_BANK_CODES)))
        )

        if start_date is not None:
            query = query.filter(GeneralLedger.posting_date >= start_date)
        if end_date is not None:
            query = query.filter(GeneralLedger.posting_date <= end_date)

        return query.first()
