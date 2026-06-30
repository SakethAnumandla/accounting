from decimal import Decimal

from sqlalchemy.orm import Session

from app.reports.filters import UniversalReportFilter
from app.reports.formatter import format_report_period
from app.repositories.reports.report_query_repository import ReportQueryRepository
from app.schemas.reports.report import ProfitLossReportData


class ProfitLossReportBuilder:

    def __init__(self, query_repository: ReportQueryRepository) -> None:
        self.query_repository = query_repository

    def build(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> ProfitLossReportData:
        resolved = self.query_repository.resolve_filters(db, filters)

        revenue_rows = self.query_repository.get_revenue(db, resolved)
        cogs_rows = self.query_repository.get_cogs_accounts(db, resolved)
        opex_rows = self.query_repository.get_operating_expense_accounts(
            db, resolved
        )

        revenue = [self._row_dict(r) for r in revenue_rows]
        cogs = [self._row_dict(r) for r in cogs_rows]
        operating_expenses = [self._row_dict(r) for r in opex_rows]

        total_revenue = sum(
            (Decimal(str(r.amount)) for r in revenue_rows),
            Decimal("0.00"),
        )
        total_cogs = sum(
            (Decimal(str(r.amount)) for r in cogs_rows),
            Decimal("0.00"),
        )
        total_operating_expenses = sum(
            (Decimal(str(r.amount)) for r in opex_rows),
            Decimal("0.00"),
        )

        gross_profit = total_revenue - total_cogs
        net_profit = gross_profit - total_operating_expenses

        return ProfitLossReportData(
            revenue=revenue,
            cogs=cogs,
            operating_expenses=operating_expenses,
            total_revenue=total_revenue,
            total_cogs=total_cogs,
            gross_profit=gross_profit,
            total_operating_expenses=total_operating_expenses,
            net_profit=net_profit,
            period=format_report_period(
                resolved.start_date,
                resolved.end_date,
            ),
        )

    @staticmethod
    def _row_dict(row) -> dict:
        return {
            "account_code": row.account_code,
            "account_name": row.account_name,
            "amount": row.amount,
        }
