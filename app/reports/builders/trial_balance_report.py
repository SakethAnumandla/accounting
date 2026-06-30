from decimal import Decimal

from sqlalchemy.orm import Session

from app.exceptions import TrialBalanceMismatchException
from app.reports.filters import UniversalReportFilter
from app.repositories.reports.report_query_repository import ReportQueryRepository
from app.schemas.reports.report import TrialBalanceReportData


class TrialBalanceReportBuilder:

    def __init__(self, query_repository: ReportQueryRepository) -> None:
        self.query_repository = query_repository

    def build(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> TrialBalanceReportData:
        resolved = self.query_repository.resolve_filters(db, filters)
        rows = self.query_repository.get_trial_balance(db, resolved)

        items = [
            {
                "account_id": row.account_id,
                "account_code": row.account_code,
                "account_name": row.account_name,
                "total_debit": row.total_debit,
                "total_credit": row.total_credit,
            }
            for row in rows
        ]

        total_debit = sum(
            (Decimal(str(r.total_debit)) for r in rows),
            Decimal("0.00"),
        )
        total_credit = sum(
            (Decimal(str(r.total_credit)) for r in rows),
            Decimal("0.00"),
        )
        is_balanced = total_debit == total_credit

        if not is_balanced:
            raise TrialBalanceMismatchException(total_debit, total_credit)

        return TrialBalanceReportData(
            items=items,
            total_debit=total_debit,
            total_credit=total_credit,
            is_balanced=is_balanced,
        )
