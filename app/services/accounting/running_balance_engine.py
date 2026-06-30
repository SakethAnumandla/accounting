from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.constants import NormalBalance
from app.models.chart_of_account import ChartOfAccount
from app.models.general_ledger import GeneralLedger
from app.models.journal import JournalEntry
from app.models.journal_line import JournalLine
from app.repositories.chart_of_account_repository import ChartOfAccountRepository
from app.repositories.general_ledger_repository import GeneralLedgerRepository


class RunningBalanceEngine:

    def __init__(
        self,
        ledger_repository: GeneralLedgerRepository,
        account_repository: ChartOfAccountRepository,
    ) -> None:
        self.ledger_repository = ledger_repository
        self.account_repository = account_repository

    def apply_balance(
        self,
        previous_balance: Decimal,
        debit: Decimal,
        credit: Decimal,
        normal_balance: NormalBalance,
    ) -> Decimal:
        if normal_balance == NormalBalance.DEBIT:
            return previous_balance + debit - credit
        return previous_balance + credit - debit

    def build_ledger_entries_for_journal(
        self,
        db: Session,
        journal: JournalEntry,
    ) -> list[GeneralLedger]:
        """Build all ledger rows for a journal with batched account lookups."""
        lines = sorted(journal.journal_lines, key=lambda line: line.line_number)
        if not lines:
            return []

        account_ids = {line.account_id for line in lines}
        accounts = self.account_repository.get_by_ids(db, account_ids)

        balance_cache: dict[int, Decimal] = {}
        for account_id in account_ids:
            balance_cache[account_id] = self.ledger_repository.get_last_running_balance(
                db,
                account_id,
                before_date=journal.journal_date,
            )

        entries: list[GeneralLedger] = []
        for line in lines:
            account = accounts[line.account_id]
            previous = balance_cache[line.account_id]
            running_balance = self.apply_balance(
                previous,
                line.debit,
                line.credit,
                account.normal_balance,
            )
            balance_cache[line.account_id] = running_balance
            entries.append(
                GeneralLedger(
                    journal_id=journal.id,
                    journal_line_id=line.id,
                    account_id=line.account_id,
                    posting_date=journal.journal_date,
                    debit=line.debit,
                    credit=line.credit,
                    running_balance=running_balance,
                )
            )
        return entries

    def build_ledger_entry(
        self,
        db: Session,
        *,
        journal_id: int,
        journal_line_id: int,
        account_id: int,
        posting_date,
        debit: Decimal,
        credit: Decimal,
    ) -> GeneralLedger:
        account = self.account_repository.get_by_id(db, account_id)
        assert account is not None

        previous = self.ledger_repository.get_last_running_balance(
            db,
            account_id,
            before_date=posting_date,
        )
        running_balance = self.apply_balance(
            previous,
            debit,
            credit,
            account.normal_balance,
        )

        return GeneralLedger(
            journal_id=journal_id,
            journal_line_id=journal_line_id,
            account_id=account_id,
            posting_date=posting_date,
            debit=debit,
            credit=credit,
            running_balance=running_balance,
        )

    def recalculate_entries(
        self,
        db: Session,
        entries: list[GeneralLedger],
    ) -> list[GeneralLedger]:
        account_cache: dict[int, ChartOfAccount] = {}
        balances: dict[int, Decimal] = {}

        for entry in sorted(entries, key=lambda e: (e.account_id, e.posting_date, e.id)):
            if entry.account_id not in account_cache:
                account = self.account_repository.get_by_id(db, entry.account_id)
                account_cache[entry.account_id] = account

            account = account_cache[entry.account_id]
            previous = balances.get(
                entry.account_id,
                self.ledger_repository.get_last_running_balance(
                    db,
                    entry.account_id,
                    before_date=entry.posting_date,
                ),
            )
            entry.running_balance = self.apply_balance(
                previous,
                entry.debit,
                entry.credit,
                account.normal_balance,
            )
            balances[entry.account_id] = entry.running_balance

        return entries
