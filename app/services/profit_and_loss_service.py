from decimal import Decimal

from sqlalchemy.orm import Session

from app.repositories.profit_and_loss_repository import ProfitAndLossRepository
from app.schemas.filters import DateRangeFilter
from app.schemas.profit_and_loss import (
    ProfitAndLossItem,
    ProfitAndLossResponse,
)
from app.audit.audit_manager import AuditManager
from app.services.base import BaseService


class ProfitAndLossService(BaseService):

    def __init__(
        self,
        repository: ProfitAndLossRepository,
        audit_manager: AuditManager | None = None,
    ) -> None:
        super().__init__(audit_manager)
        self.repository = repository

    def get_profit_and_loss(
        self,
        db: Session,
        filters: DateRangeFilter | None = None,
    ) -> ProfitAndLossResponse:
        filters = filters or DateRangeFilter()

        def handler() -> ProfitAndLossResponse:
            kwargs = {
                "start_date": filters.start_date,
                "end_date": filters.end_date,
            }
            revenue = self._map_rows(self.repository.get_revenue_accounts(db, **kwargs))
            expenses = self._map_rows(self.repository.get_expense_accounts(db, **kwargs))

            total_revenue = sum((i.amount for i in revenue), Decimal("0.00"))
            total_expenses = sum((i.amount for i in expenses), Decimal("0.00"))

            return ProfitAndLossResponse(
                revenue=revenue,
                expenses=expenses,
                total_revenue=total_revenue,
                total_expenses=total_expenses,
                net_profit=total_revenue - total_expenses,
            )

        return self._run_read("get_profit_and_loss", handler)

    def _map_rows(self, rows) -> list[ProfitAndLossItem]:
        return [
            ProfitAndLossItem(
                account_code=row.account_code,
                account_name=row.account_name,
                amount=row.amount,
            )
            for row in rows
        ]
