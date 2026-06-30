from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.constants import CashFlowCategory
from app.reports.filters import UniversalReportFilter
from app.reports.formatter import format_report_period
from app.repositories.reports.report_query_repository import ReportQueryRepository
from app.schemas.reports.report import CashFlowReportData


class CashFlowReportBuilder:

    def __init__(self, query_repository: ReportQueryRepository) -> None:
        self.query_repository = query_repository

    def build(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> CashFlowReportData:
        resolved = self.query_repository.resolve_filters(db, filters)

        operating = self._build_activity(
            db, resolved, CashFlowCategory.OPERATING
        )
        investing = self._build_activity(
            db, resolved, CashFlowCategory.INVESTING
        )
        financing = self._build_activity(
            db, resolved, CashFlowCategory.FINANCING
        )

        opening_cash = self.query_repository.get_cash_balance(
            db,
            self._day_before(resolved.start_date),
        )
        closing_cash = self.query_repository.get_cash_balance(
            db,
            resolved.end_date,
        )
        net_cash_flow = (
            operating["total"]
            + investing["total"]
            + financing["total"]
        )

        return CashFlowReportData(
            operating=operating,
            investing=investing,
            financing=financing,
            opening_cash=opening_cash,
            closing_cash=closing_cash,
            net_cash_flow=net_cash_flow,
            period=format_report_period(
                resolved.start_date,
                resolved.end_date,
            ),
        )

    def _build_activity(
        self,
        db: Session,
        filters: UniversalReportFilter,
        category: CashFlowCategory,
    ) -> dict:
        rows = self.query_repository.get_cash_flow_category(
            db, category, filters
        )
        items = [
            {
                "account_code": row.account_code,
                "account_name": row.account_name,
                "amount": row.amount,
            }
            for row in rows
        ]
        total = sum(
            (Decimal(str(row.amount)) for row in rows),
            Decimal("0.00"),
        )
        return {
            "category": category.value,
            "items": items,
            "total": total,
        }

    @staticmethod
    def _day_before(start_date):
        if not start_date:
            return None
        from datetime import timedelta

        return start_date - timedelta(days=1)
