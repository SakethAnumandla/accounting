from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.general_ledger import GeneralLedger
from app.repositories.base_repository import BaseRepository


class GeneralLedgerRepository(BaseRepository[GeneralLedger]):

    def __init__(self) -> None:
        super().__init__(GeneralLedger)

    def get_last_running_balance(
        self,
        db: Session,
        account_id: int,
        before_date: date | None = None,
    ) -> Decimal:
        query = (
            db.query(GeneralLedger.running_balance)
            .filter(GeneralLedger.account_id == account_id)
        )
        if before_date is not None:
            query = query.filter(GeneralLedger.posting_date <= before_date)

        result = query.order_by(
            GeneralLedger.posting_date.desc(),
            GeneralLedger.id.desc(),
        ).first()

        return result[0] if result else Decimal("0.00")
