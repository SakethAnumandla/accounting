import math
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, selectinload

from app.core.account_codes import CASH_AND_BANK_CODES
from app.core.constants import AccountType, CashFlowCategory, JournalStatus
from app.models.chart_of_account import ChartOfAccount
from app.models.general_ledger import GeneralLedger
from app.models.journal import JournalEntry
from app.reports.filters import UniversalReportFilter, resolve_filter_dates
from app.repositories.accounting_period_repository import AccountingPeriodRepository
from app.repositories.balance_sheet_repository import BalanceSheetRepository
from app.repositories.cash_flow_repository import CashFlowRepository
from app.repositories.fiscal_year_repository import FiscalYearRepository
from app.repositories.journal_repository import JournalRepository
from app.repositories.ledger_repository import LedgerRepository
from app.repositories.profit_and_loss_repository import ProfitAndLossRepository
from app.repositories.trial_balance_repository import TrialBalanceRepository
from app.utils.pagination import PaginatedResult


_JOURNAL_SORT_COLUMNS = {
    "journal_date": JournalEntry.journal_date,
    "journal_number": JournalEntry.journal_number,
    "reference_number": JournalEntry.reference_number,
    "status": JournalEntry.status,
    "total_debit": JournalEntry.total_debit,
    "total_credit": JournalEntry.total_credit,
    "created_at": JournalEntry.created_at,
}

_LEDGER_SORT_COLUMNS = {
    "posting_date": GeneralLedger.posting_date,
    "debit": GeneralLedger.debit,
    "credit": GeneralLedger.credit,
    "running_balance": GeneralLedger.running_balance,
}


class ReportQueryRepository:

    def __init__(
        self,
        journal_repository: JournalRepository,
        ledger_repository: LedgerRepository,
        trial_balance_repository: TrialBalanceRepository,
        profit_and_loss_repository: ProfitAndLossRepository,
        balance_sheet_repository: BalanceSheetRepository,
        cash_flow_repository: CashFlowRepository,
        fiscal_year_repository: FiscalYearRepository,
        accounting_period_repository: AccountingPeriodRepository,
    ) -> None:
        self.journal_repository = journal_repository
        self.ledger_repository = ledger_repository
        self.trial_balance_repository = trial_balance_repository
        self.profit_and_loss_repository = profit_and_loss_repository
        self.balance_sheet_repository = balance_sheet_repository
        self.cash_flow_repository = cash_flow_repository
        self.fiscal_year_repository = fiscal_year_repository
        self.accounting_period_repository = accounting_period_repository

    def resolve_filters(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> UniversalReportFilter:
        fiscal_start = fiscal_end = period_start = period_end = None

        if filters.fiscal_year_id:
            fiscal_year = self.fiscal_year_repository.get_by_id(
                db, filters.fiscal_year_id
            )
            if fiscal_year:
                fiscal_start = fiscal_year.start_date
                fiscal_end = fiscal_year.end_date

        if filters.accounting_period_id:
            period = self.accounting_period_repository.get_by_id(
                db, filters.accounting_period_id
            )
            if period:
                period_start = period.start_date
                period_end = period.end_date

        return resolve_filter_dates(
            filters,
            fiscal_year_start=fiscal_start,
            fiscal_year_end=fiscal_end,
            period_start=period_start,
            period_end=period_end,
        )

    def query_journals(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> tuple[list[JournalEntry], int]:
        query = db.query(JournalEntry).options(
            selectinload(JournalEntry.journal_lines)
        )

        if filters.start_date:
            query = query.filter(JournalEntry.journal_date >= filters.start_date)
        if filters.end_date:
            query = query.filter(JournalEntry.journal_date <= filters.end_date)
        if filters.journal_status:
            query = query.filter(JournalEntry.status == filters.journal_status)
        if filters.entry_type:
            query = query.filter(JournalEntry.entry_type == filters.entry_type)
        if filters.journal_number:
            query = query.filter(
                JournalEntry.journal_number.ilike(f"%{filters.journal_number}%")
            )
        if filters.reference_number:
            query = query.filter(
                JournalEntry.reference_number.ilike(
                    f"%{filters.reference_number}%"
                )
            )
        if filters.narration:
            query = query.filter(
                JournalEntry.narration.ilike(f"%{filters.narration}%")
            )
        if filters.search:
            pattern = f"%{filters.search}%"
            query = query.filter(
                or_(
                    JournalEntry.journal_number.ilike(pattern),
                    JournalEntry.reference_number.ilike(pattern),
                    JournalEntry.narration.ilike(pattern),
                )
            )

        sort_col = _JOURNAL_SORT_COLUMNS.get(
            filters.sort or "journal_date",
            JournalEntry.journal_date,
        )
        if filters.order == "desc":
            query = query.order_by(sort_col.desc(), JournalEntry.id.desc())
        else:
            query = query.order_by(sort_col.asc(), JournalEntry.id.asc())

        total = query.count()
        items = (
            query.offset((filters.page - 1) * filters.page_size)
            .limit(filters.page_size)
            .all()
        )
        return items, total

    def journal_period_totals(
        self,
        db: Session,
        *,
        start_date: date | None,
        end_date: date | None,
        journal_status: JournalStatus | None = None,
    ) -> tuple[tuple[Decimal, Decimal], tuple[Decimal, Decimal]]:
        def _aggregate(
            *,
            before: date | None = None,
            through: date | None = None,
        ) -> tuple[Decimal, Decimal]:
            query = db.query(
                func.coalesce(func.sum(JournalEntry.total_debit), 0),
                func.coalesce(func.sum(JournalEntry.total_credit), 0),
            )
            if before is not None:
                query = query.filter(JournalEntry.journal_date < before)
            if through is not None:
                query = query.filter(JournalEntry.journal_date <= through)
            if journal_status:
                query = query.filter(JournalEntry.status == journal_status)

            result = query.first()
            if not result:
                return Decimal("0.00"), Decimal("0.00")
            return Decimal(str(result[0])), Decimal(str(result[1]))

        if start_date:
            opening = _aggregate(before=start_date)
        else:
            opening = (Decimal("0.00"), Decimal("0.00"))

        if end_date:
            closing = _aggregate(through=end_date)
        elif start_date:
            period = db.query(
                func.coalesce(func.sum(JournalEntry.total_debit), 0),
                func.coalesce(func.sum(JournalEntry.total_credit), 0),
            ).filter(JournalEntry.journal_date >= start_date)
            if journal_status:
                period = period.filter(JournalEntry.status == journal_status)
            period_result = period.first()
            p_debit = (
                Decimal(str(period_result[0]))
                if period_result
                else Decimal("0.00")
            )
            p_credit = (
                Decimal(str(period_result[1]))
                if period_result
                else Decimal("0.00")
            )
            closing = (opening[0] + p_debit, opening[1] + p_credit)
        else:
            closing = _aggregate()

        return opening, closing

    def query_ledger(
        self,
        db: Session,
        filters: UniversalReportFilter,
        account_ids: list[int],
    ) -> tuple[list[GeneralLedger], int]:
        query = self.ledger_repository._filtered_query(
            db,
            start_date=filters.start_date,
            end_date=filters.end_date,
            search=filters.search,
        )

        if account_ids:
            query = query.filter(GeneralLedger.account_id.in_(account_ids))

        if filters.account_type:
            query = query.filter(
                GeneralLedger.account.has(
                    ChartOfAccount.account_type == filters.account_type
                )
            )

        sort_col = _LEDGER_SORT_COLUMNS.get(
            filters.sort or "posting_date",
            GeneralLedger.posting_date,
        )
        if filters.order == "desc":
            query = query.order_by(sort_col.desc(), GeneralLedger.id.desc())
        else:
            query = query.order_by(sort_col.asc(), GeneralLedger.id.asc())

        total = query.count()
        items = (
            query.offset((filters.page - 1) * filters.page_size)
            .limit(filters.page_size)
            .all()
        )
        return items, total

    def stream_ledger_rows(
        self,
        db: Session,
        filters: UniversalReportFilter,
        account_ids: list[int],
    ):
        from collections.abc import Generator

        stream = self.ledger_repository.stream_ledger(
            db,
            account_ids=account_ids or None,
            start_date=filters.start_date,
            end_date=filters.end_date,
            search=filters.search,
        )

        def _rows() -> Generator[dict, None, None]:
            for item in stream:
                if filters.account_type and (
                    not item.account
                    or item.account.account_type != filters.account_type
                ):
                    continue
                yield {
                    "Date": item.posting_date,
                    "Account": item.account.account_code if item.account else "",
                    "Account Name": item.account.account_name if item.account else "",
                    "Debit": item.debit,
                    "Credit": item.credit,
                    "Running Balance": item.running_balance,
                }

        return _rows()

    def ledger_opening_balance(
        self,
        db: Session,
        account_ids: list[int],
        before_date: date | None,
    ) -> tuple[Decimal, Decimal]:
        if not before_date:
            return Decimal("0.00"), Decimal("0.00")

        day_before = before_date - timedelta(days=1)
        query = db.query(
            func.coalesce(func.sum(GeneralLedger.debit), 0),
            func.coalesce(func.sum(GeneralLedger.credit), 0),
        ).filter(GeneralLedger.posting_date <= day_before)

        if account_ids:
            query = query.filter(GeneralLedger.account_id.in_(account_ids))

        result = query.first()
        if not result:
            return Decimal("0.00"), Decimal("0.00")
        return Decimal(str(result[0])), Decimal(str(result[1]))

    def ledger_closing_balance(
        self,
        db: Session,
        account_ids: list[int],
        end_date: date | None,
    ) -> tuple[Decimal, Decimal]:
        query = db.query(
            func.coalesce(func.sum(GeneralLedger.debit), 0),
            func.coalesce(func.sum(GeneralLedger.credit), 0),
        )
        if end_date:
            query = query.filter(GeneralLedger.posting_date <= end_date)
        if account_ids:
            query = query.filter(GeneralLedger.account_id.in_(account_ids))

        result = query.first()
        if not result:
            return Decimal("0.00"), Decimal("0.00")
        return Decimal(str(result[0])), Decimal(str(result[1]))

    def get_trial_balance(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ):
        return self.trial_balance_repository.get_trial_balance(
            db,
            start_date=filters.start_date,
            end_date=filters.end_date,
        )

    def get_revenue(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ):
        return self.profit_and_loss_repository.get_revenue_accounts(
            db,
            start_date=filters.start_date,
            end_date=filters.end_date,
        )

    def get_expense_accounts(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ):
        return self.profit_and_loss_repository.get_expense_accounts(
            db,
            start_date=filters.start_date,
            end_date=filters.end_date,
        )

    def get_cogs_accounts(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ):
        rows = self.get_expense_accounts(db, filters)
        return [
            row
            for row in rows
            if self._is_cogs_account(row.account_code, row.account_name)
        ]

    def get_operating_expense_accounts(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ):
        rows = self.get_expense_accounts(db, filters)
        return [
            row
            for row in rows
            if not self._is_cogs_account(row.account_code, row.account_name)
        ]

    def get_balance_sheet_assets(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ):
        end = filters.as_of_date or filters.end_date
        return self.balance_sheet_repository.get_assets(
            db,
            as_of_date=end,
        )

    def get_balance_sheet_liabilities(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ):
        end = filters.as_of_date or filters.end_date
        return self.balance_sheet_repository.get_liabilities(
            db,
            as_of_date=end,
        )

    def get_balance_sheet_equity(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ):
        end = filters.as_of_date or filters.end_date
        return self.balance_sheet_repository.get_equity(
            db,
            as_of_date=end,
        )

    def get_net_income_as_of(
        self,
        db: Session,
        as_of_date: date | None,
    ) -> Decimal:
        return self.balance_sheet_repository.get_net_income(
            db,
            as_of_date=as_of_date,
        )

    def get_cash_flow_category(
        self,
        db: Session,
        category: CashFlowCategory,
        filters: UniversalReportFilter,
    ):
        return self.cash_flow_repository.get_by_category(
            db,
            category,
            start_date=filters.start_date,
            end_date=filters.end_date,
        )

    def get_cash_balance(
        self,
        db: Session,
        as_of_date: date | None,
    ) -> Decimal:
        query = (
            db.query(
                func.coalesce(
                    func.sum(GeneralLedger.debit - GeneralLedger.credit),
                    0,
                )
            )
            .join(ChartOfAccount, ChartOfAccount.id == GeneralLedger.account_id)
            .filter(ChartOfAccount.account_code.in_(list(CASH_AND_BANK_CODES)))
        )
        if as_of_date:
            query = query.filter(GeneralLedger.posting_date <= as_of_date)
        result = query.scalar()
        return Decimal(str(result)) if result else Decimal("0.00")

    @staticmethod
    def _is_cogs_account(account_code: str, account_name: str) -> bool:
        name_lower = account_name.lower()
        if account_code.startswith("50"):
            return True
        return "cogs" in name_lower or "cost of goods" in name_lower

    @staticmethod
    def paginate(
        items: list,
        total: int,
        filters: UniversalReportFilter,
    ) -> PaginatedResult:
        return PaginatedResult(
            items=items,
            total=total,
            page=filters.page,
            page_size=filters.page_size,
            total_pages=math.ceil(total / filters.page_size) if total else 0,
        )
