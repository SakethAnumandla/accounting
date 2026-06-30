from datetime import date

from sqlalchemy.orm import Session

from app.exceptions.accounting_engine import ClosedFiscalYearException, ClosedPeriodException
from app.repositories.accounting_period_repository import AccountingPeriodRepository
from app.repositories.fiscal_year_repository import FiscalYearRepository


class FiscalValidator:

    def __init__(
        self,
        period_repository: AccountingPeriodRepository,
        fiscal_year_repository: FiscalYearRepository,
    ) -> None:
        self.period_repository = period_repository
        self.fiscal_year_repository = fiscal_year_repository

    def validate_transaction_date(self, db: Session, transaction_date: date) -> None:
        fiscal_year = self.fiscal_year_repository.get_for_date(db, transaction_date)

        if fiscal_year is None:
            return

        if fiscal_year.is_closed:
            raise ClosedFiscalYearException()

        period = self.period_repository.get_for_date(db, transaction_date)

        if period is None:
            return

        if period.is_closed:
            raise ClosedPeriodException(
                f"Accounting period '{period.name}' is closed."
            )
