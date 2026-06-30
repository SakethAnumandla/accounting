from datetime import date
from decimal import Decimal

from sqlalchemy import func, or_
from collections.abc import Generator

from sqlalchemy.orm import Session, joinedload, load_only

from app.models.chart_of_account import ChartOfAccount
from app.models.general_ledger import GeneralLedger
from app.repositories.base_repository import BaseRepository

_LEDGER_ORDER = (
    GeneralLedger.posting_date,
    GeneralLedger.id,
)

_LEDGER_LIST_COLUMNS = load_only(
    GeneralLedger.id,
    GeneralLedger.journal_id,
    GeneralLedger.journal_line_id,
    GeneralLedger.account_id,
    GeneralLedger.posting_date,
    GeneralLedger.debit,
    GeneralLedger.credit,
    GeneralLedger.running_balance,
)

_ACCOUNT_PROJECTION = load_only(
    ChartOfAccount.id,
    ChartOfAccount.account_code,
    ChartOfAccount.account_name,
)

_ACCOUNT_EAGER_LOAD = [
    joinedload(GeneralLedger.account).options(_ACCOUNT_PROJECTION),
]


class LedgerRepository(BaseRepository[GeneralLedger]):

    def __init__(self) -> None:
        super().__init__(GeneralLedger)

    def _filtered_query(
        self,
        db: Session,
        *,
        account_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        search: str | None = None,
        account_code: str | None = None,
    ):
        query = self._base_query(db, _ACCOUNT_EAGER_LOAD).options(_LEDGER_LIST_COLUMNS)

        if account_id is not None:
            query = query.filter(GeneralLedger.account_id == account_id)

        if account_code is not None:
            query = query.filter(
                GeneralLedger.account.has(account_code=account_code)
            )

        if start_date is not None:
            query = query.filter(GeneralLedger.posting_date >= start_date)

        if end_date is not None:
            query = query.filter(GeneralLedger.posting_date <= end_date)

        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    GeneralLedger.account.has(
                        ChartOfAccount.account_name.ilike(pattern)
                    ),
                    GeneralLedger.account.has(
                        ChartOfAccount.account_code.ilike(pattern)
                    ),
                )
            )

        return query.order_by(*_LEDGER_ORDER)

    def query_ledger(
        self,
        db: Session,
        *,
        account_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        search: str | None = None,
        account_code: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ):
        query = self._filtered_query(
            db,
            account_id=account_id,
            start_date=start_date,
            end_date=end_date,
            search=search,
            account_code=account_code,
        )
        total = query.count()
        items = (
            query.offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total

    def stream_ledger(
        self,
        db: Session,
        *,
        account_id: int | None = None,
        account_ids: list[int] | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        search: str | None = None,
        account_code: str | None = None,
        chunk_size: int | None = None,
    ) -> Generator[GeneralLedger, None, None]:
        from app.core.config import settings

        query = self._filtered_query(
            db,
            account_id=account_id,
            start_date=start_date,
            end_date=end_date,
            search=search,
            account_code=account_code,
        ).options(_LEDGER_LIST_COLUMNS)

        if account_ids:
            query = query.filter(GeneralLedger.account_id.in_(account_ids))

        size = chunk_size or settings.QUERY_CHUNK_SIZE
        yield from query.yield_per(size)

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

    def get_general_ledger(
        self,
        db: Session,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ):
        return self.query_ledger(
            db,
            start_date=start_date,
            end_date=end_date,
            search=search,
            page=page,
            page_size=page_size,
        )

    def get_account_ledger(
        self,
        db: Session,
        account_id: int,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ):
        return self.query_ledger(
            db,
            account_id=account_id,
            start_date=start_date,
            end_date=end_date,
            search=search,
            page=page,
            page_size=page_size,
        )

    def get_cash_ledger(self, db: Session, **kwargs):
        return self.query_ledger(db, account_code="1000", **kwargs)

    def get_bank_ledger(self, db: Session, **kwargs):
        return self.query_ledger(db, account_code="1010", **kwargs)

    def get_gst_ledger(self, db: Session, **kwargs):
        return self.query_ledger(db, account_code="2100", **kwargs)
