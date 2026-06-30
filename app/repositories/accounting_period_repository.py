from datetime import date

from sqlalchemy.orm import Session

from app.models.accounting_period import AccountingPeriod
from app.repositories.base_repository import BaseRepository


class AccountingPeriodRepository(BaseRepository[AccountingPeriod]):

    def __init__(self) -> None:
        super().__init__(AccountingPeriod)

    def get_for_date(
        self,
        db: Session,
        target_date: date,
    ) -> AccountingPeriod | None:
        return (
            db.query(AccountingPeriod)
            .filter(
                AccountingPeriod.start_date <= target_date,
                AccountingPeriod.end_date >= target_date,
            )
            .first()
        )

    def get_open_for_date(
        self,
        db: Session,
        target_date: date,
    ) -> AccountingPeriod | None:
        return (
            db.query(AccountingPeriod)
            .filter(
                AccountingPeriod.start_date <= target_date,
                AccountingPeriod.end_date >= target_date,
                AccountingPeriod.is_closed.is_(False),
            )
            .first()
        )
