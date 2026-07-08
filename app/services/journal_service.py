from sqlalchemy.orm import Session

from app.audit.audit_manager import AuditManager
from app.audit.events import journal_created, journal_deleted, journal_updated
from app.audit.serializers import journal_snapshot
from app.core.constants import EntryType, JournalStatus
from app.exceptions import JournalNotDraftException, JournalNotFoundException
from app.exceptions.accounting_engine import ImmutableJournalException
from app.models.journal import JournalEntry
from app.models.journal_line import JournalLine
from app.integrations.bizwy.events.accounting_event import AccountingEvent
from app.repositories.chart_of_account_repository import ChartOfAccountRepository
from app.repositories.journal_repository import JournalRepository
from app.schemas.journal import JournalCreate, JournalLineCreate, JournalUpdate
from app.schemas.service_result import ServiceResult
from app.services.accounting.fiscal_validator import FiscalValidator
from app.services.accounting.sequence_service import SequenceService
from app.services.base import BaseService
from app.services.validators.journal_validator import JournalValidator


class JournalService(BaseService):

    def __init__(
        self,
        repository: JournalRepository,
        account_repository: ChartOfAccountRepository,
        sequence_service: SequenceService,
        fiscal_validator: FiscalValidator,
        audit_manager: AuditManager,
    ) -> None:
        super().__init__(audit_manager)
        self.repository = repository
        self.validator = JournalValidator(account_repository)
        self.sequence_service = sequence_service
        self.fiscal_validator = fiscal_validator

    def create(
        self,
        db: Session,
        journal_data: JournalCreate,
    ) -> ServiceResult[JournalEntry]:
        totals: dict = {}

        def validate() -> None:
            debit, credit = self.validator.validate_create(db, journal_data)
            totals["debit"] = debit
            totals["credit"] = credit
            self.fiscal_validator.validate_transaction_date(
                db, journal_data.journal_date
            )

        def process() -> JournalEntry:
            journal = JournalEntry(
                journal_number=self.sequence_service.next_journal_number(db),
                journal_date=journal_data.journal_date,
                reference_number=journal_data.reference_number,
                source_type=journal_data.source_type,
                source_id=journal_data.source_id,
                narration=journal_data.narration,
                entry_type=journal_data.entry_type,
                total_debit=totals["debit"],
                total_credit=totals["credit"],
                status=JournalStatus.DRAFT,
            )
            for line in journal_data.journal_lines:
                journal.journal_lines.append(
                    JournalLine(
                        account_id=line.account_id,
                        line_number=line.line_number,
                        description=line.description,
                        debit=line.debit,
                        credit=line.credit,
                    )
                )
            return self.repository.create(db, journal)

        return self._run_write(
            db,
            operation="create_journal",
            validate=validate,
            process=process,
            audit=journal_created,
            message="Journal created successfully.",
        )

    def create_from_accounting_event(
        self,
        db: Session,
        event: AccountingEvent,
    ) -> ServiceResult[JournalEntry]:
        """
        Creates a Journal from an Accounting Event.
        Used by Expense and Order integrations.
        """
        journal_date = (
            event.transaction_date.date()
            if hasattr(event.transaction_date, "date")
            else event.transaction_date
        )

        journal = JournalCreate(
            journal_date=journal_date,
            reference_number=event.reference_number,
            source_type=event.source,
            source_id=str(event.reference_id) if event.reference_id else None,
            narration=event.narration,
            entry_type=EntryType.SYSTEM,
            journal_lines=[
                JournalLineCreate(
                    account_id=entry.account_id,
                    line_number=index + 1,
                    description=entry.narration,
                    debit=entry.debit,
                    credit=entry.credit,
                )
                for index, entry in enumerate(event.entries)
            ],
        )

        return self.create(
            db=db,
            journal_data=journal,
        )

    def get_all(self, db: Session) -> list[JournalEntry]:
        return self._run_read(
            "list_journals",
            lambda: self.repository.get_all(db),
        )

    def query(self, db: Session, filters):
        return self._run_read(
            "query_journals",
            lambda: self.repository.query(db, filters),
        )

    def get_by_id(self, db: Session, journal_id: int) -> JournalEntry:
        return self._run_read(
            "get_journal",
            lambda: self._get_journal_or_raise(db, journal_id),
        )

    def update(
        self,
        db: Session,
        journal_id: int,
        journal_data: JournalUpdate,
    ) -> ServiceResult[JournalEntry]:
        journal = self._get_journal_or_raise(db, journal_id)
        before = journal_snapshot(journal)

        def validate() -> None:
            self._ensure_mutable(journal, "updated")
            if journal_data.journal_date:
                self.fiscal_validator.validate_transaction_date(
                    db, journal_data.journal_date
                )

        def process() -> JournalEntry:
            update_data = journal_data.model_dump(exclude_unset=True)
            update_data.pop("journal_lines", None)
            for key, value in update_data.items():
                setattr(journal, key, value)
            return self.repository.update(db, journal)

        return self._run_write(
            db,
            operation="update_journal",
            validate=validate,
            process=process,
            audit=journal_updated(before),
            message="Journal updated successfully.",
        )

    def delete(
        self,
        db: Session,
        journal_id: int,
    ) -> ServiceResult[dict]:
        journal = self._get_journal_or_raise(db, journal_id)
        before = journal_snapshot(journal)

        def validate() -> None:
            self._ensure_mutable(journal, "deleted")

        return self._run_write(
            db,
            operation="delete_journal",
            validate=validate,
            process=lambda: self.repository.delete(db, journal) or {"id": journal_id},
            audit=journal_deleted(journal_id, before),
            message="Journal deleted successfully.",
        )

    def _ensure_mutable(self, journal: JournalEntry, action: str) -> None:
        if journal.status == JournalStatus.POSTED:
            raise ImmutableJournalException(action)
        if journal.status != JournalStatus.DRAFT:
            raise JournalNotDraftException(action)

    def _get_journal_or_raise(
        self,
        db: Session,
        journal_id: int,
    ) -> JournalEntry:
        journal = self.repository.get_by_id(db, journal_id)
        if not journal:
            raise JournalNotFoundException(journal_id)
        return journal
