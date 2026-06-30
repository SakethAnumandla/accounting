from sqlalchemy.orm import Session

from app.reports.filters import UniversalReportFilter
from app.repositories.reports.report_query_repository import ReportQueryRepository
from app.schemas.ledger import LedgerResponse
from app.schemas.reports.report import BalanceSummary, LedgerReportData


class LedgerReportBuilder:

    def __init__(self, query_repository: ReportQueryRepository) -> None:
        self.query_repository = query_repository

    def build(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> LedgerReportData:
        resolved = self.query_repository.resolve_filters(db, filters)
        account_ids = self._resolve_account_ids(resolved)

        items, total = self.query_repository.query_ledger(
            db, resolved, account_ids
        )

        open_debit, open_credit = self.query_repository.ledger_opening_balance(
            db,
            account_ids,
            resolved.start_date,
        )
        close_debit, close_credit = self.query_repository.ledger_closing_balance(
            db,
            account_ids,
            resolved.end_date,
        )

        transactions = self.query_repository.paginate(
            [
                {
                    **LedgerResponse.model_validate(item).model_dump(),
                    "account_code": item.account.account_code if item.account else "",
                    "account_name": item.account.account_name if item.account else "",
                }
                for item in items
            ],
            total,
            resolved,
        )

        return LedgerReportData(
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
            account_id=resolved.account_id,
            account_ids=account_ids,
        )

    def _resolve_account_ids(self, filters: UniversalReportFilter) -> list[int]:
        ids = filters.parsed_account_ids()
        if filters.account_id and filters.account_id not in ids:
            ids.append(filters.account_id)
        return ids
