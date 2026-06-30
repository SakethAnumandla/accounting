import math
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.models.general_ledger import GeneralLedger
from app.repositories.ledger_repository import LedgerRepository
from app.schemas.filters import LedgerFilter
from app.audit.audit_manager import AuditManager
from app.services.base import BaseService
from app.utils.pagination import PaginatedResult


class LedgerService(BaseService):

    def __init__(
        self,
        repository: LedgerRepository,
        audit_manager: AuditManager | None = None,
    ) -> None:
        super().__init__(audit_manager)
        self.repository = repository

    def get_general_ledger(
        self,
        db: Session,
        filters: LedgerFilter | None = None,
    ) -> PaginatedResult[Any]:
        filters = filters or LedgerFilter()
        return self._run_read(
            "get_general_ledger",
            lambda: self._query_ledger(
                db,
                self.repository.get_general_ledger,
                filters,
            ),
        )

    def get_account_ledger(
        self,
        db: Session,
        account_id: int,
        filters: LedgerFilter | None = None,
    ) -> PaginatedResult[Any]:
        filters = filters or LedgerFilter()

        def query_fn(
            session: Session,
            *,
            start_date=None,
            end_date=None,
            search=None,
            page=1,
            page_size=50,
        ):
            return self.repository.get_account_ledger(
                session,
                account_id,
                start_date=start_date,
                end_date=end_date,
                search=search,
                page=page,
                page_size=page_size,
            )

        return self._run_read(
            "get_account_ledger",
            lambda: self._query_ledger(db, query_fn, filters),
        )

    def get_cash_ledger(
        self,
        db: Session,
        filters: LedgerFilter | None = None,
    ) -> PaginatedResult[Any]:
        filters = filters or LedgerFilter()
        return self._run_read(
            "get_cash_ledger",
            lambda: self._query_ledger(
                db,
                self.repository.get_cash_ledger,
                filters,
            ),
        )

    def get_bank_ledger(
        self,
        db: Session,
        filters: LedgerFilter | None = None,
    ) -> PaginatedResult[Any]:
        filters = filters or LedgerFilter()
        return self._run_read(
            "get_bank_ledger",
            lambda: self._query_ledger(
                db,
                self.repository.get_bank_ledger,
                filters,
            ),
        )

    def get_gst_ledger(
        self,
        db: Session,
        filters: LedgerFilter | None = None,
    ) -> PaginatedResult[Any]:
        filters = filters or LedgerFilter()
        return self._run_read(
            "get_gst_ledger",
            lambda: self._query_ledger(
                db,
                self.repository.get_gst_ledger,
                filters,
            ),
        )

    def _query_ledger(
        self,
        db: Session,
        query_fn,
        filters: LedgerFilter,
    ) -> PaginatedResult[Any]:
        items, total = query_fn(
            db,
            start_date=filters.start_date,
            end_date=filters.end_date,
            search=filters.search,
            page=filters.page,
            page_size=filters.page_size,
        )
        total_pages = math.ceil(total / filters.page_size) if total else 0
        return PaginatedResult(
            items=items,
            total=total,
            page=filters.page,
            page_size=filters.page_size,
            total_pages=total_pages,
        )
