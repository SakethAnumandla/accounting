from datetime import date

from sqlalchemy import extract, func
from sqlalchemy.orm import Session

from app.core.account_codes import CASH_AND_BANK_CODES
from app.core.constants import AccountType, JournalStatus
from app.models.chart_of_account import ChartOfAccount
from app.models.general_ledger import GeneralLedger
from app.models.journal import JournalEntry
from app.repositories.base_repository import BaseRepository


class DashboardRepository(BaseRepository[JournalEntry]):

    def __init__(self) -> None:
        super().__init__(JournalEntry)

    def get_total_accounts(self, db: Session) -> int:
        return db.query(func.count(ChartOfAccount.id)).scalar() or 0

    def get_total_journal_entries(self, db: Session) -> int:
        return self.count(db)

    def get_total_posted_journals(self, db: Session) -> int:
        return self.count(db, status=JournalStatus.POSTED)

    def get_total_draft_journals(self, db: Session) -> int:
        return self.count(db, status=JournalStatus.DRAFT)

    def get_daily_journals(self, db: Session, *, on_date: date | None = None) -> int:
        target = on_date or date.today()
        return (
            db.query(func.count(JournalEntry.id))
            .filter(JournalEntry.journal_date == target)
            .scalar()
            or 0
        )

    def get_yearly_journals(self, db: Session, *, year: int | None = None) -> int:
        target_year = year or date.today().year
        return (
            db.query(func.count(JournalEntry.id))
            .filter(extract("year", JournalEntry.journal_date) == target_year)
            .scalar()
            or 0
        )

    def get_monthly_journals(
        self,
        db: Session,
        *,
        year: int | None = None,
        month: int | None = None,
    ) -> int:
        today = date.today()
        year = year or today.year
        month = month or today.month
        return (
            db.query(func.count(JournalEntry.id))
            .filter(
                extract("year", JournalEntry.journal_date) == year,
                extract("month", JournalEntry.journal_date) == month,
            )
            .scalar()
            or 0
        )

    def get_total_debit(self, db: Session):
        return (
            db.query(func.coalesce(func.sum(GeneralLedger.debit), 0))
            .scalar()
            or 0
        )

    def get_total_credit(self, db: Session):
        return (
            db.query(func.coalesce(func.sum(GeneralLedger.credit), 0))
            .scalar()
            or 0
        )

    def get_cash_balance(self, db: Session):
        return (
            db.query(
                func.coalesce(
                    func.sum(GeneralLedger.debit - GeneralLedger.credit),
                    0,
                )
            )
            .join(
                ChartOfAccount,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(ChartOfAccount.account_code.in_(list(CASH_AND_BANK_CODES)))
            .scalar()
            or 0
        )

    def get_monthly_revenue(
        self,
        db: Session,
        *,
        year: int | None = None,
        month: int | None = None,
    ):
        today = date.today()
        year = year or today.year
        month = month or today.month
        return (
            db.query(
                func.coalesce(
                    func.sum(GeneralLedger.credit - GeneralLedger.debit),
                    0,
                )
            )
            .join(
                ChartOfAccount,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(
                ChartOfAccount.account_type == AccountType.REVENUE,
                extract("year", GeneralLedger.posting_date) == year,
                extract("month", GeneralLedger.posting_date) == month,
            )
            .scalar()
            or 0
        )

    def get_monthly_expenses(
        self,
        db: Session,
        *,
        year: int | None = None,
        month: int | None = None,
    ):
        today = date.today()
        year = year or today.year
        month = month or today.month
        return (
            db.query(
                func.coalesce(
                    func.sum(GeneralLedger.debit - GeneralLedger.credit),
                    0,
                )
            )
            .join(
                ChartOfAccount,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(
                ChartOfAccount.account_type == AccountType.EXPENSE,
                extract("year", GeneralLedger.posting_date) == year,
                extract("month", GeneralLedger.posting_date) == month,
            )
            .scalar()
            or 0
        )

    def get_yearly_revenue(
        self,
        db: Session,
        *,
        year: int | None = None,
    ):
        target_year = year or date.today().year
        return (
            db.query(
                func.coalesce(
                    func.sum(GeneralLedger.credit - GeneralLedger.debit),
                    0,
                )
            )
            .join(
                ChartOfAccount,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(
                ChartOfAccount.account_type == AccountType.REVENUE,
                extract("year", GeneralLedger.posting_date) == target_year,
            )
            .scalar()
            or 0
        )

    def get_yearly_expenses(
        self,
        db: Session,
        *,
        year: int | None = None,
    ):
        target_year = year or date.today().year
        return (
            db.query(
                func.coalesce(
                    func.sum(GeneralLedger.debit - GeneralLedger.credit),
                    0,
                )
            )
            .join(
                ChartOfAccount,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(
                ChartOfAccount.account_type == AccountType.EXPENSE,
                extract("year", GeneralLedger.posting_date) == target_year,
            )
            .scalar()
            or 0
        )

    def get_net_profit(self, db: Session):
        revenue = (
            db.query(
                func.coalesce(
                    func.sum(GeneralLedger.credit - GeneralLedger.debit),
                    0,
                )
            )
            .join(
                ChartOfAccount,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(ChartOfAccount.account_type == AccountType.REVENUE)
            .scalar()
            or 0
        )

        expense = (
            db.query(
                func.coalesce(
                    func.sum(GeneralLedger.debit - GeneralLedger.credit),
                    0,
                )
            )
            .join(
                ChartOfAccount,
                ChartOfAccount.id == GeneralLedger.account_id,
            )
            .filter(ChartOfAccount.account_type == AccountType.EXPENSE)
            .scalar()
            or 0
        )

        return revenue - expense
