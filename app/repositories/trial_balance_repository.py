from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.chart_of_account import ChartOfAccount
from app.models.general_ledger import GeneralLedger
from app.repositories.base_repository import BaseRepository


class TrialBalanceRepository(BaseRepository[ChartOfAccount]):

    def __init__(self) -> None:
        super().__init__(ChartOfAccount)

    def get_trial_balance(
        self,
        db: Session,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        query = (
            db.query(
                ChartOfAccount.id.label("account_id"),
                ChartOfAccount.account_code.label("account_code"),
                ChartOfAccount.account_name.label("account_name"),
                func.coalesce(func.sum(GeneralLedger.debit), 0).label("total_debit"),
                func.coalesce(func.sum(GeneralLedger.credit), 0).label("total_credit"),
            )
            .outerjoin(
                GeneralLedger,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
        )

        if start_date is not None:
            query = query.filter(GeneralLedger.posting_date >= start_date)
        if end_date is not None:
            query = query.filter(GeneralLedger.posting_date <= end_date)

        return (
            query.group_by(
                ChartOfAccount.id,
                ChartOfAccount.account_code,
                ChartOfAccount.account_name,
            )
            .order_by(ChartOfAccount.account_code)
            .all()
        )
