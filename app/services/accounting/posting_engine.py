from datetime import datetime

from sqlalchemy.orm import Session

from app.core.constants import JournalStatus
from app.exceptions import (
    JournalAlreadyPostedException,
    JournalNotBalancedException,
    JournalNotDraftException,
    JournalNotFoundException,
)
from app.models.journal import JournalEntry
from app.repositories.chart_of_account_repository import ChartOfAccountRepository
from app.repositories.general_ledger_repository import GeneralLedgerRepository
from app.repositories.journal_repository import JournalRepository
from app.services.accounting.fiscal_validator import FiscalValidator
from app.services.accounting.running_balance_engine import RunningBalanceEngine
from app.services.validators.chart_of_account_validator import ChartOfAccountValidator


class PostingEngine:

    def __init__(
        self,
        journal_repository: JournalRepository,
        ledger_repository: GeneralLedgerRepository,
        account_repository: ChartOfAccountRepository,
        running_balance_engine: RunningBalanceEngine,
        fiscal_validator: FiscalValidator,
    ) -> None:
        self.journal_repository = journal_repository
        self.ledger_repository = ledger_repository
        self.account_validator = ChartOfAccountValidator(account_repository)
        self.running_balance_engine = running_balance_engine
        self.fiscal_validator = fiscal_validator

    def validate_and_post(self, db: Session, journal_id: int) -> JournalEntry:
        journal = self.journal_repository.get_by_id_for_update(db, journal_id)

        if not journal:
            raise JournalNotFoundException(journal_id)

        if journal.status != JournalStatus.DRAFT:
            if journal.status == JournalStatus.POSTED:
                raise JournalAlreadyPostedException()
            raise JournalNotDraftException("posted")

        if not journal.journal_lines:
            from app.exceptions.accounting_engine import EmptyJournalException
            raise EmptyJournalException()

        total_debit = sum(line.debit for line in journal.journal_lines)
        total_credit = sum(line.credit for line in journal.journal_lines)
        if total_debit != total_credit:
            raise JournalNotBalancedException()

        self.fiscal_validator.validate_transaction_date(db, journal.journal_date)

        for line in journal.journal_lines:
            self.account_validator.validate_for_posting(db, line.account_id)

        ledger_entries = self.running_balance_engine.build_ledger_entries_for_journal(
            db,
            journal,
        )

        self.ledger_repository.bulk_create(db, ledger_entries, refresh=False)

        journal.status = JournalStatus.POSTED
        journal.posted_at = datetime.utcnow()
        return self.journal_repository.update(db, journal)
