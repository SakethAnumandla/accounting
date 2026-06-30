from decimal import Decimal

from sqlalchemy.orm import Session

from app.exceptions import BalanceSheetMismatchException
from app.repositories.balance_sheet_repository import BalanceSheetRepository
from app.schemas.balance_sheet import (
    BalanceSheetItem,
    BalanceSheetResponse,
)
from app.schemas.filters import DateRangeFilter
from app.audit.audit_manager import AuditManager
from app.services.base import BaseService


class BalanceSheetService(BaseService):

    def __init__(
        self,
        repository: BalanceSheetRepository,
        audit_manager: AuditManager | None = None,
    ) -> None:
        super().__init__(audit_manager)
        self.repository = repository

    def get_balance_sheet(
        self,
        db: Session,
        filters: DateRangeFilter | None = None,
    ) -> BalanceSheetResponse:
        filters = filters or DateRangeFilter()

        def handler() -> BalanceSheetResponse:
            kwargs = {
                "start_date": filters.start_date,
                "end_date": filters.end_date,
            }
            assets = self._map_rows(self.repository.get_assets(db, **kwargs))
            liabilities = self._map_rows(self.repository.get_liabilities(db, **kwargs))
            equity = self._map_rows(self.repository.get_equity(db, **kwargs))

            total_assets = sum((i.amount for i in assets), Decimal("0.00"))
            total_liabilities = sum((i.amount for i in liabilities), Decimal("0.00"))
            total_equity = sum((i.amount for i in equity), Decimal("0.00"))
            liabilities_equity = total_liabilities + total_equity

            if total_assets != liabilities_equity:
                self.logger.warning(
                    "Balance sheet mismatch: assets=%s liabilities+equity=%s",
                    total_assets,
                    liabilities_equity,
                )
                raise BalanceSheetMismatchException(total_assets, liabilities_equity)

            return BalanceSheetResponse(
                assets=assets,
                liabilities=liabilities,
                equity=equity,
                total_assets=total_assets,
                total_liabilities=total_liabilities,
                total_equity=total_equity,
                total_liabilities_and_equity=liabilities_equity,
            )

        return self._run_read("get_balance_sheet", handler)

    def _map_rows(self, rows) -> list[BalanceSheetItem]:
        return [
            BalanceSheetItem(
                account_code=row.account_code,
                account_name=row.account_name,
                amount=row.amount,
            )
            for row in rows
        ]
