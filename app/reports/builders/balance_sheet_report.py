from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.account_codes import CURRENT_EARNINGS_CODE, CURRENT_EARNINGS_NAME
from app.exceptions import BalanceSheetMismatchException
from app.reports.filters import UniversalReportFilter
from app.repositories.reports.report_query_repository import ReportQueryRepository
from app.schemas.reports.report import BalanceSheetReportData


class BalanceSheetReportBuilder:

    def __init__(self, query_repository: ReportQueryRepository) -> None:
        self.query_repository = query_repository

    def build(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> BalanceSheetReportData:
        resolved = self.query_repository.resolve_filters(db, filters)
        as_of = resolved.as_of_date or resolved.end_date

        asset_rows = self.query_repository.get_balance_sheet_assets(db, resolved)
        liability_rows = self.query_repository.get_balance_sheet_liabilities(
            db, resolved
        )
        equity_rows = self.query_repository.get_balance_sheet_equity(db, resolved)

        assets = [self._row_dict(r) for r in asset_rows]
        liabilities = [self._row_dict(r) for r in liability_rows]
        equity = [self._row_dict(r) for r in equity_rows]

        net_income = self.query_repository.get_net_income_as_of(db, as_of)
        if net_income != 0:
            equity = self._with_current_earnings(equity, net_income)

        total_assets = sum(
            (Decimal(str(r["amount"])) for r in assets),
            Decimal("0.00"),
        )
        total_liabilities = sum(
            (Decimal(str(r["amount"])) for r in liabilities),
            Decimal("0.00"),
        )
        total_equity = sum(
            (Decimal(str(r["amount"])) for r in equity),
            Decimal("0.00"),
        )
        total_liabilities_and_equity = total_liabilities + total_equity
        is_balanced = total_assets == total_liabilities_and_equity

        if not is_balanced:
            raise BalanceSheetMismatchException(
                total_assets,
                total_liabilities_and_equity,
            )

        return BalanceSheetReportData(
            assets=assets,
            liabilities=liabilities,
            equity=equity,
            total_assets=total_assets,
            total_liabilities=total_liabilities,
            total_equity=total_equity,
            total_liabilities_and_equity=total_liabilities_and_equity,
            is_balanced=is_balanced,
            as_of_date=as_of,
            current_year_earnings=net_income,
        )

    @staticmethod
    def _row_dict(row) -> dict:
        return {
            "account_code": row.account_code,
            "account_name": row.account_name,
            "amount": row.amount,
        }

    @staticmethod
    def _with_current_earnings(equity: list[dict], net_income: Decimal) -> list[dict]:
        updated = [dict(row) for row in equity]
        for row in updated:
            if row["account_code"] == CURRENT_EARNINGS_CODE:
                row["amount"] = Decimal(str(row["amount"])) + net_income
                return updated
        updated.append(
            {
                "account_code": CURRENT_EARNINGS_CODE,
                "account_name": CURRENT_EARNINGS_NAME,
                "amount": net_income,
            }
        )
        return updated
