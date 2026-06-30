from datetime import date

from sqlalchemy.orm import Session

from app.models.fiscal_year import FiscalYear
from app.repositories.base_repository import BaseRepository


class FiscalYearRepository(BaseRepository[FiscalYear]):

    def __init__(self) -> None:
        super().__init__(FiscalYear)

    def get_for_date(
        self,
        db: Session,
        target_date: date,
    ) -> FiscalYear | None:
        return (
            db.query(FiscalYear)
            .filter(
                FiscalYear.start_date <= target_date,
                FiscalYear.end_date >= target_date,
            )
            .first()
        )

    def get_active(self, db: Session) -> FiscalYear | None:
        return (
            db.query(FiscalYear)
            .filter(FiscalYear.is_active.is_(True))
            .first()
        )
