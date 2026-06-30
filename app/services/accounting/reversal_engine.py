from datetime import datetime

from sqlalchemy.orm import Session

from app.core.constants import JournalStatus
from app.exceptions import (
    JournalAlreadyReversedException,
    JournalNotFoundException,
    JournalNotPostedException,
)
from app.models.journal import JournalEntry
from app.models.journal_line import JournalLine
from app.repositories.general_ledger_repository import GeneralLedgerRepository
from app.repositories.journal_line_repository import JournalLineRepository
from app.repositories.journal_repository import JournalRepository
from app.services.accounting.fiscal_validator import FiscalValidator
from app.services.accounting.running_balance_engine import RunningBalanceEngine
from app.services.accounting.sequence_service import SequenceService


class ReversalEngine:

    def __init__(
        self,
        journal_repository: JournalRepository,
        journal_line_repository: JournalLineRepository,
        ledger_repository: GeneralLedgerRepository,
        running_balance_engine: RunningBalanceEngine,
        sequence_service: SequenceService,
        fiscal_validator: FiscalValidator,
    ) -> None:
        self.journal_repository = journal_repository
        self.journal_line_repository = journal_line_repository
        self.ledger_repository = ledger_repository
        self.running_balance_engine = running_balance_engine
        self.sequence_service = sequence_service
        self.fiscal_validator = fiscal_validator

    def validate_and_reverse(self, db: Session, journal_id: int) -> JournalEntry:
        journal = self.journal_repository.get_by_id_for_update(db, journal_id)

        if not journal:
            raise JournalNotFoundException(journal_id)
        if journal.status != JournalStatus.POSTED:
            raise JournalNotPostedException()
        if journal.is_reversed:
            raise JournalAlreadyReversedException()

        self.fiscal_validator.validate_transaction_date(db, journal.journal_date)

        reversal = JournalEntry(
            journal_number=self.sequence_service.next_reversal_number(db),
            journal_date=journal.journal_date,
            reference_number=journal.reference_number,
            narration=f"Reversal of {journal.journal_number}",
            entry_type=journal.entry_type,
            total_debit=journal.total_credit,
            total_credit=journal.total_debit,
            status=JournalStatus.POSTED,
            posted_at=datetime.utcnow(),
            reversal_of=journal.id,
        )
        reversal = self.journal_repository.create(db, reversal)

        ledger_entries = []
        for line in journal.journal_lines:
            reversal_line = self.journal_line_repository.create(
                db,
                JournalLine(
                    journal_id=reversal.id,
                    account_id=line.account_id,
                    line_number=line.line_number,
                    description=line.description,
                    debit=line.credit,
                    credit=line.debit,
                ),
            )
            ledger_entries.append(
                self.running_balance_engine.build_ledger_entry(
                    db,
                    journal_id=reversal.id,
                    journal_line_id=reversal_line.id,
                    account_id=line.account_id,
                    posting_date=reversal.journal_date,
                    debit=reversal_line.debit,
                    credit=reversal_line.credit,
                )
            )

        self.ledger_repository.bulk_create(db, ledger_entries)

        journal.is_reversed = True
        journal.status = JournalStatus.REVERSED
        self.journal_repository.update(db, journal)
        return reversal
