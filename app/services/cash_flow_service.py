from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.constants import CashFlowCategory
from app.repositories.cash_flow_repository import CashFlowRepository
from app.schemas.cash_flow import CashFlowActivity, CashFlowItem, CashFlowResponse
from app.schemas.filters import DateRangeFilter
from app.audit.audit_manager import AuditManager
from app.services.base import BaseService


class CashFlowService(BaseService):

    def __init__(
        self,
        repository: CashFlowRepository,
        audit_manager: AuditManager | None = None,
    ) -> None:
        super().__init__(audit_manager)
        self.repository = repository

    def get_cash_flow(
        self,
        db: Session,
        filters: DateRangeFilter | None = None,
    ) -> CashFlowResponse:
        filters = filters or DateRangeFilter()

        def handler() -> CashFlowResponse:
            kwargs = {
                "start_date": filters.start_date,
                "end_date": filters.end_date,
            }
            operating = self._activity(
                db, CashFlowCategory.OPERATING, **kwargs
            )
            investing = self._activity(
                db, CashFlowCategory.INVESTING, **kwargs
            )
            financing = self._activity(
                db, CashFlowCategory.FINANCING, **kwargs
            )

            cash_movement = self.repository.get_cash_movement(db, **kwargs)
            inflows = cash_movement.inflows if cash_movement else Decimal("0.00")
            outflows = cash_movement.outflows if cash_movement else Decimal("0.00")

            return CashFlowResponse(
                operating=operating,
                investing=investing,
                financing=financing,
                cash_inflows=inflows,
                cash_outflows=outflows,
                net_cash_flow=inflows - outflows,
            )

        return self._run_read("get_cash_flow", handler)

    def _activity(
        self,
        db: Session,
        category: CashFlowCategory,
        **kwargs,
    ) -> CashFlowActivity:
        rows = self.repository.get_by_category(db, category, **kwargs)
        items = [
            CashFlowItem(
                account_code=row.account_code,
                account_name=row.account_name,
                amount=row.amount,
            )
            for row in rows
        ]
        total = sum((item.amount for item in items), Decimal("0.00"))
        return CashFlowActivity(category=category, items=items, total=total)
