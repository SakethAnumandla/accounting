import math

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, load_only

from app.models.chart_of_account import ChartOfAccount
from app.models.general_ledger import GeneralLedger
from app.models.journal_line import JournalLine
from app.repositories.base_repository import BaseRepository
from app.schemas.filters import ChartOfAccountListFilter
from app.utils.pagination import PaginatedResult
from app.utils.sorting import resolve_order_by


class ChartOfAccountRepository(BaseRepository[ChartOfAccount]):

    SORTABLE_FIELDS = {
        "account_code": ChartOfAccount.account_code,
        "account_name": ChartOfAccount.account_name,
        "created_at": ChartOfAccount.created_at,
        "account_type": ChartOfAccount.account_type,
        "status": ChartOfAccount.status,
    }

    def __init__(self) -> None:
        super().__init__(ChartOfAccount)

    def get_by_code(
        self,
        db: Session,
        account_code: str,
    ) -> ChartOfAccount | None:
        return self.get(db, account_code=account_code)

    def get_all(self, db: Session) -> list[ChartOfAccount]:
        return super().get_all(
            db,
            order_by=ChartOfAccount.account_code,
        )

    def get_by_ids(
        self,
        db: Session,
        account_ids: set[int] | list[int],
    ) -> dict[int, ChartOfAccount]:
        if not account_ids:
            return {}
        rows = (
            self._base_query(db)
            .filter(ChartOfAccount.id.in_(list(account_ids)))
            .all()
        )
        return {row.id: row for row in rows}

    def query(
        self,
        db: Session,
        filters: ChartOfAccountListFilter,
    ) -> PaginatedResult[ChartOfAccount]:
        query = self._base_query(db)

        if filters.account_type is not None:
            query = query.filter(ChartOfAccount.account_type == filters.account_type)
        if filters.status is not None:
            query = query.filter(ChartOfAccount.status == filters.status)
        if filters.is_active is not None:
            query = query.filter(ChartOfAccount.is_active == filters.is_active)
        if filters.search:
            term = f"%{filters.search}%"
            query = query.filter(
                or_(
                    ChartOfAccount.account_name.ilike(term),
                    ChartOfAccount.account_code.ilike(term),
                )
            )

        order_by = resolve_order_by(
            ChartOfAccount,
            filters.sort,
            filters.order,
            default=ChartOfAccount.account_code,
            allowed_fields=self.SORTABLE_FIELDS,
        )
        query = query.order_by(order_by)
        query = query.options(
            load_only(
                ChartOfAccount.id,
                ChartOfAccount.account_code,
                ChartOfAccount.account_name,
                ChartOfAccount.description,
                ChartOfAccount.account_type,
                ChartOfAccount.normal_balance,
                ChartOfAccount.parent_account_id,
                ChartOfAccount.level,
                ChartOfAccount.allow_posting,
                ChartOfAccount.is_active,
                ChartOfAccount.is_system,
                ChartOfAccount.status,
                ChartOfAccount.cash_flow_category,
            )
        )

        total = query.count()
        items = (
            query.offset(filters.offset)
            .limit(filters.page_size)
            .all()
        )
        return PaginatedResult(
            items=items,
            total=total,
            page=filters.page,
            page_size=filters.page_size,
            total_pages=math.ceil(total / filters.page_size) if total else 0,
        )

    def has_children(self, db: Session, account_id: int) -> bool:
        return self.count(db, parent_account_id=account_id) > 0

    def has_references(self, db: Session, account_id: int) -> bool:
        journal_ref = (
            db.query(func.count(JournalLine.id))
            .filter(JournalLine.account_id == account_id)
            .scalar()
            or 0
        )
        ledger_ref = (
            db.query(func.count(GeneralLedger.id))
            .filter(GeneralLedger.account_id == account_id)
            .scalar()
            or 0
        )
        child_ref = (
            db.query(func.count(ChartOfAccount.id))
            .filter(ChartOfAccount.parent_account_id == account_id)
            .scalar()
            or 0
        )
        return (journal_ref + ledger_ref + child_ref) > 0
