from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.account_codes import CURRENT_EARNINGS_CODE, CURRENT_EARNINGS_NAME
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
        as_of = filters.end_date

        def handler() -> BalanceSheetResponse:
            assets = self._map_rows(
                self.repository.get_assets(db, as_of_date=as_of)
            )
            liabilities = self._map_rows(
                self.repository.get_liabilities(db, as_of_date=as_of)
            )
            equity = self._map_rows(
                self.repository.get_equity(db, as_of_date=as_of)
            )

            # Roll unclosed P&L into equity so Assets = Liabilities + Equity.
            net_income = self.repository.get_net_income(db, as_of_date=as_of)
            if net_income != 0:
                equity = self._with_current_earnings(equity, net_income)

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
                as_of_date=as_of,
                is_balanced=True,
                current_year_earnings=net_income,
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

    @staticmethod
    def _with_current_earnings(
        equity: list[BalanceSheetItem],
        net_income: Decimal,
    ) -> list[BalanceSheetItem]:
        updated = list(equity)
        for item in updated:
            if item.account_code == CURRENT_EARNINGS_CODE:
                item.amount = Decimal(str(item.amount)) + net_income
                return updated
        updated.append(
            BalanceSheetItem(
                account_code=CURRENT_EARNINGS_CODE,
                account_name=CURRENT_EARNINGS_NAME,
                amount=net_income,
            )
        )
        return updated
