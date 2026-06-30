from decimal import Decimal

from sqlalchemy.orm import Session

from app.reports.filters import UniversalReportFilter
from app.repositories.reports.report_query_repository import ReportQueryRepository
from app.schemas.journal import JournalResponse
from app.schemas.reports.report import BalanceSummary, JournalReportData


class JournalReportBuilder:

    def __init__(self, query_repository: ReportQueryRepository) -> None:
        self.query_repository = query_repository

    def build(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> JournalReportData:
        resolved = self.query_repository.resolve_filters(db, filters)
        items, total = self.query_repository.query_journals(db, resolved)

        (open_debit, open_credit), (close_debit, close_credit) = (
            self.query_repository.journal_period_totals(
                db,
                start_date=resolved.start_date,
                end_date=resolved.end_date,
                journal_status=resolved.journal_status,
            )
        )

        transactions = self.query_repository.paginate(
            [JournalResponse.model_validate(item) for item in items],
            total,
            resolved,
        )

        return JournalReportData(
            opening_balance=BalanceSummary(
                total_debit=open_debit,
                total_credit=open_credit,
                balance=open_debit - open_credit,
            ),
            transactions=transactions,
            closing_balance=BalanceSummary(
                total_debit=close_debit,
                total_credit=close_credit,
                balance=close_debit - close_credit,
            ),
        )
